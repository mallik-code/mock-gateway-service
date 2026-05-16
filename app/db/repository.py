"""
Gateway transaction persistence and query helpers.

All functions are synchronous and intended to be called via
asyncio.to_thread() so they never block the event loop.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import asc, desc, func, select

from app.db.models import GatewayTransaction
from app.db.session import get_session, is_db_available


def _mask_token(token: str | None) -> str | None:
    """Return last 6 chars prefixed with '...' — never store the full token."""
    if not token:
        return None
    tail = token[-6:] if len(token) >= 6 else token
    return f"...{tail}"


def _extract_amount(operation: str, request_payload: dict, wallet_type: str | None) -> float | None:
    """Pull the monetary amount from the request payload."""
    txn = request_payload.get("TRANSACTION", request_payload)
    if wallet_type:
        # Wallet CCAUTH amounts arrive as cents (integer string) — convert to dollars
        raw = (
            txn.get("AMOUNT")
            or txn.get("CCAMT")
            or request_payload.get("AMOUNT")
            or request_payload.get("CCAMT")
        )
        if raw is not None:
            try:
                return float(raw) / 100.0
            except (TypeError, ValueError):
                pass
        return None

    op = operation.upper()
    if op in ("CCAUTH", "CCFORCEAUTH", "CCCREDIT"):
        raw = txn.get("CCAMT")
    elif op == "CCREVERSE":
        raw = txn.get("CCREVERSEAMT")
    else:
        raw = None

    if raw is not None:
        try:
            return float(raw)
        except (TypeError, ValueError):
            pass
    return None


def save_transaction(
    *,
    operation: str,
    scenario: str | None,
    request_payload: dict,
    response_payload: dict,
    processing_time_ms: int,
    wallet_type: str | None = None,
) -> None:
    """
    Persist a single gateway transaction.  No-ops silently if DB is unavailable.
    """
    if not is_db_available():
        return

    txn_data = request_payload.get("TRANSACTION", request_payload)
    resp = response_payload.get("TRANRESP", response_payload)

    success_raw = resp.get("TRANSUCCESS", "FALSE")
    success = str(success_raw).upper() == "TRUE"

    amount = _extract_amount(operation, request_payload, wallet_type)

    record = GatewayTransaction(
        id=uuid.uuid4(),
        operation=operation.upper(),
        scenario=scenario,
        amount=amount,
        currency="USD",
        transaction_guid=txn_data.get("TRANIDENTGUID"),
        rnid=txn_data.get("RNID"),
        rep_token_masked=_mask_token(txn_data.get("REPTOKEN")),
        system_trace_num=resp.get("SYSTEMTRACENUM"),
        auth_code=resp.get("CCAUTHCODE") or resp.get("SESSIONID"),
        success=success,
        response_message=resp.get("TRANRESPMESSAGE") or resp.get("RESPTYPE"),
        error_code=resp.get("TRANRESPERRCODE"),
        request_payload=request_payload,
        response_payload=response_payload,
        processing_time_ms=processing_time_ms,
        wallet_type=wallet_type,
        created_at=datetime.now(timezone.utc),
    )

    try:
        with get_session() as session:
            session.add(record)
    except Exception as exc:
        # Never let persistence errors surface to the caller
        print(f"[DB] save_transaction failed (non-fatal): {exc}")


def list_transactions(
    *,
    from_dt: datetime | None = None,
    to_dt: datetime | None = None,
    operation: str | None = None,
    status: str | None = None,   # "success" | "failed"
    scenario: str | None = None,
    wallet_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[dict], int]:
    """
    Return (rows, total_count) matching the supplied filters.
    Returns ([], 0) if DB unavailable.
    """
    if not is_db_available():
        return [], 0

    try:
        with get_session() as session:
            q = select(GatewayTransaction)
            if from_dt:
                q = q.where(GatewayTransaction.created_at >= from_dt)
            if to_dt:
                q = q.where(GatewayTransaction.created_at <= to_dt)
            if operation:
                q = q.where(GatewayTransaction.operation == operation.upper())
            if status == "success":
                q = q.where(GatewayTransaction.success.is_(True))
            elif status == "failed":
                q = q.where(GatewayTransaction.success.is_(False))
            if scenario:
                q = q.where(GatewayTransaction.scenario == scenario)
            if wallet_type:
                q = q.where(GatewayTransaction.wallet_type == wallet_type)

            total = session.scalar(select(func.count()).select_from(q.subquery()))
            rows = session.scalars(
                q.order_by(desc(GatewayTransaction.created_at))
                .limit(limit)
                .offset(offset)
            ).all()

            return [_row_to_dict(r) for r in rows], (total or 0)
    except Exception as exc:
        print(f"[DB] list_transactions failed: {exc}")
        return [], 0


def get_summary(
    *,
    from_dt: datetime | None = None,
    to_dt: datetime | None = None,
) -> dict[str, Any]:
    """
    Return aggregate metrics for the dashboard summary cards and charts.
    """
    if not is_db_available():
        return {}

    try:
        with get_session() as session:
            base_q = select(GatewayTransaction)
            if from_dt:
                base_q = base_q.where(GatewayTransaction.created_at >= from_dt)
            if to_dt:
                base_q = base_q.where(GatewayTransaction.created_at <= to_dt)

            sub = base_q.subquery()

            total = session.scalar(select(func.count()).select_from(sub)) or 0
            success_count = (
                session.scalar(
                    select(func.count()).select_from(sub).where(sub.c.success.is_(True))
                )
                or 0
            )
            failed_count = total - success_count
            total_volume = float(
                session.scalar(select(func.sum(sub.c.amount).filter(sub.c.amount.isnot(None)))) or 0
            )

            # By-operation breakdown
            by_op_rows = session.execute(
                select(sub.c.operation, func.count().label("cnt"))
                .group_by(sub.c.operation)
                .order_by(desc("cnt"))
            ).all()

            # Hourly distribution (last 24 buckets from the filtered set)
            hourly_rows = session.execute(
                select(
                    func.date_trunc("hour", sub.c.created_at).label("hour"),
                    func.count().label("cnt"),
                )
                .group_by("hour")
                .order_by(asc("hour"))
                .limit(24)
            ).all()

            return {
                "total": total,
                "success": success_count,
                "failed": failed_count,
                "success_rate": round(success_count / total * 100, 1) if total else 0,
                "total_volume": round(total_volume, 2),
                "by_operation": [{"operation": r.operation, "count": r.cnt} for r in by_op_rows],
                "hourly": [
                    {
                        "hour": r.hour.strftime("%Y-%m-%dT%H:00") if r.hour else None,
                        "count": r.cnt,
                    }
                    for r in hourly_rows
                ],
            }
    except Exception as exc:
        print(f"[DB] get_summary failed: {exc}")
        return {}


def get_all_for_download(
    *,
    from_dt: datetime | None = None,
    to_dt: datetime | None = None,
    operation: str | None = None,
    status: str | None = None,
    scenario: str | None = None,
    wallet_type: str | None = None,
) -> list[dict]:
    """Return all matching rows (no pagination) for CSV/JSON download."""
    if not is_db_available():
        return []

    try:
        with get_session() as session:
            q = select(GatewayTransaction)
            if from_dt:
                q = q.where(GatewayTransaction.created_at >= from_dt)
            if to_dt:
                q = q.where(GatewayTransaction.created_at <= to_dt)
            if operation:
                q = q.where(GatewayTransaction.operation == operation.upper())
            if status == "success":
                q = q.where(GatewayTransaction.success.is_(True))
            elif status == "failed":
                q = q.where(GatewayTransaction.success.is_(False))
            if scenario:
                q = q.where(GatewayTransaction.scenario == scenario)
            if wallet_type:
                q = q.where(GatewayTransaction.wallet_type == wallet_type)

            rows = session.scalars(
                q.order_by(asc(GatewayTransaction.created_at))
            ).all()
            return [_row_to_dict(r) for r in rows]
    except Exception as exc:
        print(f"[DB] get_all_for_download failed: {exc}")
        return []


def _row_to_dict(r: GatewayTransaction) -> dict:
    return {
        "id": str(r.id),
        "operation": r.operation,
        "scenario": r.scenario,
        "amount": float(r.amount) if r.amount is not None else None,
        "currency": r.currency,
        "transaction_guid": r.transaction_guid,
        "rnid": r.rnid,
        "rep_token_masked": r.rep_token_masked,
        "system_trace_num": r.system_trace_num,
        "auth_code": r.auth_code,
        "success": r.success,
        "response_message": r.response_message,
        "error_code": r.error_code,
        "processing_time_ms": r.processing_time_ms,
        "wallet_type": r.wallet_type,
        "created_at": r.created_at.isoformat() if r.created_at else None,
        "request_payload": r.request_payload,
        "response_payload": r.response_payload,
    }
