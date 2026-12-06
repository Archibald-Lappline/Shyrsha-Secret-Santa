import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.models.base import AdvancedBaseModel, utcnow

GROUP_STATUSES = ("open", "drawn", "revealed", "closed")
CURRENCIES = ("KZT", "RUB", "USD", "EUR")


class Group(AdvancedBaseModel):
    __tablename__ = "groups"
    __table_args__ = (
        CheckConstraint("status IN ('open', 'drawn', 'revealed', 'closed')", name="status"),
        CheckConstraint("currency IN ('KZT', 'RUB', 'USD', 'EUR')", name="currency"),
        CheckConstraint("budget >= 0", name="budget_non_negative"),
        CheckConstraint("delivery_date >= draw_date", name="delivery_after_draw"),
    )

    name: Mapped[str] = mapped_column(String(120))
    budget: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3))
    draw_date: Mapped[date] = mapped_column(Date, index=True)
    delivery_date: Mapped[date] = mapped_column(Date, index=True)
    invite_code: Mapped[str] = mapped_column(String(16), unique=True)
    organizer_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(16), default="open", server_default="open", index=True)
    drawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revealed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, server_default=func.current_timestamp()
    )

    memberships: Mapped[list["Membership"]] = relationship(  # noqa: F821
        back_populates="group", cascade="all, delete-orphan", lazy="selectin", order_by="Membership.joined_at"
    )
    exceptions: Mapped[list["ExceptionPair"]] = relationship(  # noqa: F821
        cascade="all, delete-orphan", lazy="selectin", order_by="ExceptionPair.created_at"
    )

    @property
    def is_revealed(self) -> bool:
        return self.status in ("revealed", "closed")

    @property
    def member_ids(self) -> list[uuid.UUID]:
        return [m.user_id for m in self.memberships]
