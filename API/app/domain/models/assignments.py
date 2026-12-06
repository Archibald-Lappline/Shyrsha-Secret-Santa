import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, UniqueConstraint, Uuid, false
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.models.base import AdvancedBaseModel


class Assignment(AdvancedBaseModel):
    __tablename__ = "assignments"
    __table_args__ = (
        UniqueConstraint("group_id", "giver_id"),
        UniqueConstraint("group_id", "recipient_lookup"),
    )

    group_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("groups.id", ondelete="CASCADE"))
    giver_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"))
    recipient_token: Mapped[str] = mapped_column(Text)
    recipient_lookup: Mapped[str] = mapped_column(String(64))
    gift_purchased: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    gift_purchased_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    gift_received: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    gift_received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
