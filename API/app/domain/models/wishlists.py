import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.models.base import AdvancedBaseModel, utcnow


class Wishlist(AdvancedBaseModel):
    __tablename__ = "wishlists"
    __table_args__ = (UniqueConstraint("group_id", "user_id"),)

    group_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("groups.id", ondelete="CASCADE"))
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    sizes: Mapped[str] = mapped_column(String(500), default="", server_default="")
    do_not_give: Mapped[str] = mapped_column(String(2000), default="", server_default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, server_default=func.current_timestamp()
    )

    items: Mapped[list["WishlistItem"]] = relationship(  # noqa: F821
        cascade="all, delete-orphan", lazy="selectin", order_by="WishlistItem.position"
    )

    @property
    def is_filled(self) -> bool:
        return bool(self.items or self.sizes.strip() or self.do_not_give.strip())
