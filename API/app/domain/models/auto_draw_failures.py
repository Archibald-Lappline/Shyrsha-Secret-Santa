import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.models import Base
from app.domain.models.base import utcnow


class AutoDrawFailure(Base):
    __tablename__ = "auto_draw_failures"

    group_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("groups.id", ondelete="CASCADE"), primary_key=True)
    reason: Mapped[str] = mapped_column(String(64))
    last_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    notified_on: Mapped[date | None] = mapped_column(Date)
