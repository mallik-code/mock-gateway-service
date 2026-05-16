"""
UI routes — transaction dashboard and supporting JSON API.
All routes are prefixed with /ui when registered in main.py.
"""
from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timedelta, timezone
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
        "dashboard.html",
        {"request": request, "db_available": is_db_available()},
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
    fmt: str = Query("csv", regex="^(csv|json)$"),
    from_dt: Optional[str] = Query(None, alias="from"),
    to_dt: Optional[str] = Query(None, alias="to"),
    operation: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    scenario: Optional[str] = Query(None),
):
    if not is_db_available():
        return JSONResponse({"error": "Database not configured"}, status_code=503)

    f, t = _parse_range(from_dt, to_dt)
    rows = get_all_for_download(
        from_dt=f,
        to_dt=t,
        operation=operation or None,
        status=status or None,
        scenario=scenario or None,
    )

    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"transactions_{ts}.{fmt}"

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
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(s, fmt)
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None
