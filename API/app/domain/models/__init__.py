from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


from app.domain.models.users import User  # noqa: E402
from app.domain.models.refresh_tokens import RefreshToken  # noqa: E402
from app.domain.models.email_verifications import EmailVerification  # noqa: E402
from app.domain.models.telegram_logins import TelegramLogin  # noqa: E402
from app.domain.models.groups import Group  # noqa: E402
from app.domain.models.memberships import Membership  # noqa: E402
from app.domain.models.exception_pairs import ExceptionPair  # noqa: E402
from app.domain.models.wishlists import Wishlist  # noqa: E402
from app.domain.models.wishlist_items import WishlistItem  # noqa: E402
from app.domain.models.draws import Draw  # noqa: E402
from app.domain.models.assignments import Assignment  # noqa: E402
from app.domain.models.reveal_votes import RevealVote  # noqa: E402
from app.domain.models.auto_draw_failures import AutoDrawFailure  # noqa: E402
from app.domain.models.messages import Message  # noqa: E402
from app.domain.models.notifications import Notification  # noqa: E402
from app.domain.models.push_subscriptions import PushSubscription  # noqa: E402

__all__ = [
    "Base",
    "User",
    "RefreshToken",
    "TelegramLogin",
    "Group",
    "Membership",
    "ExceptionPair",
    "Wishlist",
    "WishlistItem",
    "Draw",
    "Assignment",
    "RevealVote",
    "AutoDrawFailure",
    "Message",
    "Notification",
    "PushSubscription",
]
