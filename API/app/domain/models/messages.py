import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.models.base import AdvancedBaseModel


class Message(AdvancedBaseModel):
    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint("sender_role IN ('giver', 'recipient')", name="sender_role"),
        Index("ix_messages_pair_created", "pair_id", "created_at"),
    )

    pair_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("assignments.id", ondelete="CASCADE"))
    sender_role: Mapped[str] = mapped_column(String(16))
    text: Mapped[str] = mapped_column(String(4000))
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
