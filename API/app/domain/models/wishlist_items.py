import uuid

from sqlalchemy import ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.models.base import AdvancedBaseModel


class WishlistItem(AdvancedBaseModel):
    __tablename__ = "wishlist_items"

    wishlist_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("wishlists.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    comment: Mapped[str] = mapped_column(String(1000), default="", server_default="")
    link: Mapped[str] = mapped_column(String(2048), default="", server_default="")
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
