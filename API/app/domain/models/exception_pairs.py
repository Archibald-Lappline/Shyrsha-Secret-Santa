import uuid

from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.models.base import AdvancedBaseModel


class ExceptionPair(AdvancedBaseModel):
    __tablename__ = "exception_pairs"
    __table_args__ = (
        UniqueConstraint("group_id", "user_a_id", "user_b_id"),
        CheckConstraint("user_a_id <> user_b_id", name="distinct_users"),
    )

    group_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("groups.id", ondelete="CASCADE"))
    user_a_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"))
    user_b_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"))
