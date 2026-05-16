import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Integer,
    Numeric,
    String,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class GatewayTransaction(Base):
    __tablename__ = "gateway_transactions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    operation: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    scenario: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    amount: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    transaction_guid: Mapped[str | None] = mapped_column(
        String(100), nullable=True, index=True
    )
    rnid: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # Only last 6 chars stored — e.g. "...ABC123" — never full token
    rep_token_masked: Mapped[str | None] = mapped_column(String(20), nullable=True)
    system_trace_num: Mapped[str | None] = mapped_column(String(50), nullable=True)
    auth_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, nullable=False, index=True)
    response_message: Mapped[str | None] = mapped_column(String(255), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    request_payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    response_payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    # Wall-clock ms including any asyncio.sleep for timeout scenarios
    processing_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # "APPLE_PAY", "GOOGLE_PAY", or None for non-wallet operations
    wallet_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )
