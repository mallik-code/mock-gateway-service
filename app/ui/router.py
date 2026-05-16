"""
UI routes — transaction dashboard and supporting JSON API.
All routes are prefixed with /ui when registered in main.py.
"""
from __future__ import annotations

import csv
import io
import json
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.templating import Jinja2Templates

from app.db.repository import get_all_for_download, get_summary, list_transactions
from app.db.session import is_db_available

router = APIRouter()

_templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


# ---------------------------------------------------------------------------
# Dashboard HTML
# ---------------------------------------------------------------------------

@router.get("/dashboard", response_class=HTMLResponse, include_in_schema=False)
def dashboard(request: Request):
    return _templates.TemplateResponse(
        request,
        "dashboard.html",
        {"db_available": is_db_available()},
    )


# ---------------------------------------------------------------------------
# JSON API — summary cards + charts
# ---------------------------------------------------------------------------

@router.get("/api/summary")
def api_summary(
    from_dt: Optional[str] = Query(None, alias="from"),
    to_dt: Optional[str] = Query(None, alias="to"),
):
    if not is_db_available():
        return JSONResponse({"db_available": False})

    f, t = _parse_range(from_dt, to_dt)
    data = get_summary(from_dt=f, to_dt=t)
    data["db_available"] = True
    return JSONResponse(data)


# ---------------------------------------------------------------------------
# JSON API — paginated transaction list
# ---------------------------------------------------------------------------

@router.get("/api/transactions")
def api_transactions(
    from_dt: Optional[str] = Query(None, alias="from"),
    to_dt: Optional[str] = Query(None, alias="to"),
    operation: Optional[str] = Query(None),
    status: Optional[str] = Query(None),       # "success" | "failed"
    scenario: Optional[str] = Query(None),
    wallet_type: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=200),
):
    if not is_db_available():
        return JSONResponse({"db_available": False, "rows": [], "total": 0})

    f, t = _parse_range(from_dt, to_dt)
    offset = (page - 1) * page_size
    rows, total = list_transactions(
        from_dt=f,
        to_dt=t,
        operation=operation or None,
        status=status or None,
        scenario=scenario or None,
        wallet_type=wallet_type or None,
        limit=page_size,
        offset=offset,
    )
    return JSONResponse(
        {
            "db_available": True,
            "rows": rows,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, -(-total // page_size)),  # ceiling division
        }
    )


# ---------------------------------------------------------------------------
# Download — CSV or JSON
# ---------------------------------------------------------------------------

@router.get("/api/transactions/download")
def api_download(
    fmt: str = Query("csv", pattern="^(csv|json)$"),
    day: Optional[str] = Query(None, description="Single UTC day to download, formatted YYYY-MM-DD"),
    period: Optional[str] = Query(None, pattern="^(today|7d|30d|all)$"),
    from_dt: Optional[str] = Query(None, alias="from"),
    to_dt: Optional[str] = Query(None, alias="to"),
    operation: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    scenario: Optional[str] = Query(None),
    wallet_type: Optional[str] = Query(None),
):
    if not is_db_available():
        return JSONResponse({"error": "Database not configured"}, status_code=503)

    f, t = _resolve_download_range(day=day, period=period, from_dt=from_dt, to_dt=to_dt)
    rows = get_all_for_download(
        from_dt=f,
        to_dt=t,
        operation=operation or None,
        status=status or None,
        scenario=scenario or None,
        wallet_type=wallet_type or None,
    )

    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    range_label = _download_range_label(day=day, period=period, from_dt=f, to_dt=t)
    filename = f"transactions_{range_label}_{ts}.{fmt}"

    if fmt == "json":
        content = json.dumps(rows, indent=2, default=str)
        return StreamingResponse(
            iter([content]),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    # CSV
    if not rows:
        fieldnames = [
            "id", "created_at", "operation", "scenario", "success",
            "amount", "currency", "transaction_guid", "rnid",
            "rep_token_masked", "system_trace_num", "auth_code",
            "response_message", "error_code", "processing_time_ms", "wallet_type",
        ]
    else:
        fieldnames = [k for k in rows[0].keys() if k not in ("request_payload", "response_payload")]

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)

    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _parse_range(from_str: str | None, to_str: str | None) -> tuple[datetime | None, datetime | None]:
    """Parse ISO datetime strings from query params."""
    f = _parse_dt(from_str)
    t = _parse_dt(to_str)
    return f, t


def _parse_dt(s: str | None) -> datetime | None:
    if not s:
        return None
    normalized = s.strip().replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        pass

    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(s, fmt)
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def _resolve_download_range(
    *,
    day: str | None,
    period: str | None,
    from_dt: str | None,
    to_dt: str | None,
) -> tuple[datetime | None, datetime | None]:
    if day:
        try:
            selected_day = date.fromisoformat(day)
        except ValueError:
            return None, None
        return _day_bounds(selected_day)

    if period and period != "all":
        now = datetime.now(timezone.utc)
        if period == "today":
            return _day_bounds(now.date())
        days = 7 if period == "7d" else 30
        return now - timedelta(days=days), now

    if period == "all":
        return None, None

    return _parse_range(from_dt, to_dt)


def _day_bounds(selected_day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(selected_day, time.min, tzinfo=timezone.utc)
    end = datetime.combine(selected_day, time.max, tzinfo=timezone.utc)
    return start, end


def _download_range_label(
    *,
    day: str | None,
    period: str | None,
    from_dt: datetime | None,
    to_dt: datetime | None,
) -> str:
    if day:
        return day.replace("-", "")
    if period:
        return period
    if from_dt or to_dt:
        start = from_dt.strftime("%Y%m%d") if from_dt else "start"
        end = to_dt.strftime("%Y%m%d") if to_dt else "now"
        return f"{start}_to_{end}"
    return "all"
