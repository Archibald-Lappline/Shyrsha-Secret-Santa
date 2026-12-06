import hmac
import logging
import math
import uuid
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.draws_repository import DrawsRepository
from app.application.groups_repository import GroupsRepository
from app.application.users_repository import UsersRepository
from app.domain.entities.chat import PairContext
from app.domain.entities.draw import (
    AssignmentEntity,
    DrawResultEntity,
    GivingSideEntity,
    ProgressEntity,
    ReceivingSideEntity,
    RevealedPairEntity,
    RevealEntity,
)
from app.domain.models import Assignment, AutoDrawFailure, Draw, Group, RevealVote, User
from app.domain.models.base import utcnow
from app.infrastructure.errors import AppError
from app.infrastructure.notifications_service import NotificationsService
from app.infrastructure.pair_cipher import pair_cipher
from app.infrastructure.raffle import RaffleError, compute_assignments
from app.infrastructure.users_service import UsersService
from app.settings import settings

logger = logging.getLogger(__name__)


def votes_needed(participant_count: int) -> int:
    return max(1, math.ceil(participant_count / 2))


class DrawService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.draws_repository = DrawsRepository(db)
        self.groups_repository = GroupsRepository(db)
        self.users_repository = UsersRepository(db)

    async def _group(self, group_id: uuid.UUID, *, for_update: bool = False) -> Group:
        group = await self.groups_repository.get(group_id, for_update=for_update)
        if group is None:
            raise AppError("group_not_found", 404)
        return group

    async def _member_group(self, group_id: uuid.UUID, user: User) -> Group:
        group = await self._group(group_id)
        if user.id not in group.member_ids:
            raise AppError("not_group_member", 403)
        return group

    async def run_draw(self, group_id: uuid.UUID, requested_by: User | None, trigger: str) -> DrawResultEntity:
        group = await self._group(group_id, for_update=True)
        if requested_by is not None:
            if requested_by.id not in group.member_ids:
                raise AppError("not_group_member", 403)
            if group.organizer_id != requested_by.id:
                raise AppError("organizer_only", 403)
        if group.status != "open":
            raise AppError("already_drawn", 409)
        if requested_by is None and group.draw_date > settings.today():
            raise AppError("draw_date_not_reached", 409)

        member_ids = list(group.member_ids)
        exceptions = [(e.user_a_id, e.user_b_id) for e in group.exceptions]
        try:
            mapping = compute_assignments(member_ids, exceptions)
        except RaffleError as err:
            code = f"raffle_{err.reason}"
            params: dict[str, Any] = {}
            if err.blocked_user_id is not None:
                blocked = await self.users_repository.get_by_id(err.blocked_user_id)
                params = {"userId": str(err.blocked_user_id), "name": blocked.display_name if blocked else "?"}
            await self.db.commit()
            if trigger == "schedule":
                await self._report_auto_failure(group_id, code, params)
            raise AppError(code, 422, params) from err

        now = utcnow()
        draw = Draw(group_id=group_id, participant_count=len(member_ids), trigger=trigger, drawn_at=now)
        self.draws_repository.add(draw)
        for giver, recipient in mapping.items():
            self.draws_repository.add(
                Assignment(
                    group_id=group_id,
                    giver_id=giver,
                    recipient_token=pair_cipher.encrypt_recipient(group_id, recipient),
                    recipient_lookup=pair_cipher.lookup(group_id, recipient),
                )
            )
        group.status = "drawn"
        group.drawn_at = now
        await self.draws_repository.delete_failure(group_id)
        try:
            await self.db.commit()
        except IntegrityError as exc:
            await self.db.rollback()
            raise AppError("already_drawn", 409) from exc

        await NotificationsService(self.db).notify_group(group, "draw", member_ids)
        return DrawResultEntity(group_id=str(group_id), status="drawn", drawn_at=now, participant_count=len(member_ids))

    async def _report_auto_failure(self, group_id: uuid.UUID, code: str, params: dict[str, Any]) -> None:
        group = await self._group(group_id)
        failure = await self.draws_repository.get_failure(group_id)
        if failure is None:
            failure = AutoDrawFailure(group_id=group_id, reason=code)
            self.draws_repository.add_failure(failure)
        failure.reason = code
        failure.last_attempt_at = utcnow()
        today = settings.today()
        notify = failure.notified_on != today
        failure.notified_on = today
        await self.db.commit()
        if notify:
            await NotificationsService(self.db).notify_draw_failed(group, code, params)

    async def _giving(self, group_id: uuid.UUID, user_id: uuid.UUID) -> Assignment | None:
        return await self.draws_repository.assignment_by_giver(group_id, user_id)

    async def _receiving(self, group_id: uuid.UUID, user_id: uuid.UUID) -> Assignment | None:
        return await self.draws_repository.assignment_by_lookup(group_id, pair_cipher.lookup(group_id, user_id))

    async def my_assignment(self, group_id: uuid.UUID, user: User) -> AssignmentEntity:
        group = await self._member_group(group_id, user)
        if group.status == "open":
            return AssignmentEntity(group_id=str(group_id), drawn=False, revealed=False, giving=None, receiving=None)

        revealed = group.is_revealed
        giving = await self._giving(group_id, user.id)
        receiving = await self._receiving(group_id, user.id)
        recipient_id = pair_cipher.decrypt_recipient(group_id, giving.recipient_token) if giving else None
        wanted = [recipient_id] if recipient_id else []
        if revealed and receiving:
            wanted.append(receiving.giver_id)
        users = await self.users_repository.get_by_ids(wanted)

        return AssignmentEntity(
            group_id=str(group_id),
            drawn=True,
            revealed=revealed,
            giving=GivingSideEntity(
                pair_id=str(giving.id),
                recipient=UsersService.profile_of(users.get(recipient_id), recipient_id),
                gift_purchased=giving.gift_purchased,
                gift_received=giving.gift_received,
            )
            if giving and recipient_id
            else None,
            receiving=ReceivingSideEntity(
                pair_id=str(receiving.id),
                gift_purchased=receiving.gift_purchased,
                gift_received=receiving.gift_received,
                giver=UsersService.profile_of(users.get(receiving.giver_id), receiving.giver_id) if revealed else None,
            )
            if receiving
            else None,
        )

    async def _require_not_closed(self, group_id: uuid.UUID) -> None:
        if (await self._group(group_id)).status == "closed":
            raise AppError("group_closed", 409)

    async def set_purchased(self, group_id: uuid.UUID, value: bool, user: User) -> AssignmentEntity:
        await self._require_not_closed(group_id)
        assignment = await self._giving(group_id, user.id)
        if assignment is None:
            raise AppError("not_giver", 404)
        assignment.gift_purchased = value
        assignment.gift_purchased_at = utcnow() if value else None
        await self.db.commit()
        return await self.my_assignment(group_id, user)

    async def set_received(self, group_id: uuid.UUID, value: bool, user: User) -> AssignmentEntity:
        await self._require_not_closed(group_id)
        assignment = await self._receiving(group_id, user.id)
        if assignment is None:
            raise AppError("not_recipient", 404)
        assignment.gift_received = value
        assignment.gift_received_at = utcnow() if value else None
        await self.db.commit()
        return await self.my_assignment(group_id, user)

    async def is_giver_of(self, group_id: uuid.UUID, giver_id: uuid.UUID, recipient_id: uuid.UUID) -> bool:
        assignment = await self._giving(group_id, giver_id)
        return bool(
            assignment and hmac.compare_digest(assignment.recipient_lookup, pair_cipher.lookup(group_id, recipient_id))
        )

    async def pair_context(self, pair_id: uuid.UUID, user_id: uuid.UUID) -> PairContext:
        assignment = await self.draws_repository.get_assignment(pair_id)
        if assignment is None:
            raise AppError("pair_not_found", 404)
        group = await self._group(assignment.group_id)
        if assignment.giver_id == user_id:
            role, counterpart = "giver", pair_cipher.decrypt_recipient(assignment.group_id, assignment.recipient_token)
        elif hmac.compare_digest(assignment.recipient_lookup, pair_cipher.lookup(assignment.group_id, user_id)):
            role, counterpart = "recipient", assignment.giver_id
        else:
            raise AppError("pair_not_found", 404)
        return PairContext(
            pair_id=pair_id,
            group_id=group.id,
            group_name=group.name,
            role=role,
            counterpart_user_id=counterpart,
            revealed=group.is_revealed,
            closed=group.status == "closed",
        )

    async def progress(self, group_id: uuid.UUID, user: User) -> ProgressEntity:
        group = await self._member_group(group_id, user)
        draw = await self.draws_repository.get(group_id)
        if draw is None:
            total = len(group.memberships)
            return ProgressEntity(
                group_id=str(group_id),
                status=group.status,
                total=total,
                purchased=0,
                received=0,
                reveal_votes=0,
                reveal_votes_needed=votes_needed(total),
                has_voted=False,
                reveal_scheduled=False,
                delivery_date=group.delivery_date,
            )
        assignments = await self.draws_repository.assignments(group_id)
        voters = await self.draws_repository.voters(group_id)
        needed = votes_needed(draw.participant_count)
        return ProgressEntity(
            group_id=str(group_id),
            status=group.status,
            total=len(assignments),
            purchased=sum(a.gift_purchased for a in assignments),
            received=sum(a.gift_received for a in assignments),
            reveal_votes=len(voters),
            reveal_votes_needed=needed,
            has_voted=user.id in voters,
            reveal_scheduled=group.status == "drawn" and len(voters) >= needed,
            delivery_date=group.delivery_date,
        )

    async def vote_reveal(self, group_id: uuid.UUID, user: User) -> ProgressEntity:
        group = await self._member_group(group_id, user)
        if group.status == "open":
            raise AppError("draw_not_done", 409)
        if group.status == "drawn" and await self.draws_repository.get_vote(group_id, user.id) is None:
            try:
                async with self.db.begin_nested():
                    self.draws_repository.add_vote(RevealVote(group_id=group_id, user_id=user.id))
                await self.db.commit()
            except IntegrityError:
                pass
            await self.maybe_reveal(group_id)
        return await self.progress(group_id, user)

    async def withdraw_vote(self, group_id: uuid.UUID, user: User) -> ProgressEntity:
        group = await self._member_group(group_id, user)
        if group.status == "drawn":
            await self.draws_repository.delete_vote(group_id, user.id)
            await self.db.commit()
        return await self.progress(group_id, user)

    async def maybe_reveal(self, group_id: uuid.UUID) -> bool:
        group = await self._group(group_id, for_update=True)
        draw = await self.draws_repository.get(group_id)
        if group.status != "drawn" or draw is None:
            await self.db.commit()
            return False
        votes = await self.draws_repository.count_votes(group_id)
        if votes < votes_needed(draw.participant_count) or settings.today() < group.delivery_date:
            await self.db.commit()
            return False
        await self._reveal(group)
        return True

    async def _reveal(self, group: Group) -> None:
        group.status = "revealed"
        group.revealed_at = utcnow()
        await self.db.commit()
        await NotificationsService(self.db).notify_group(group, "reveal", group.member_ids)

    async def _organizer_group(self, group_id: uuid.UUID, user: User) -> Group:
        group = await self._group(group_id, for_update=True)
        if user.id not in group.member_ids:
            raise AppError("not_group_member", 403)
        if group.organizer_id != user.id:
            raise AppError("organizer_only", 403)
        return group

    async def force_reveal(self, group_id: uuid.UUID, user: User) -> ProgressEntity:
        group = await self._organizer_group(group_id, user)
        if group.status == "open":
            raise AppError("reveal_needs_draw", 409)
        if group.status != "drawn":
            raise AppError("already_revealed", 409)
        await self._reveal(group)
        return await self.progress(group_id, user)

    async def close(self, group_id: uuid.UUID, user: User) -> ProgressEntity:
        group = await self._organizer_group(group_id, user)
        if group.status == "closed":
            await self.db.commit()
            return await self.progress(group_id, user)
        if group.status != "revealed":
            raise AppError("close_needs_reveal", 409)
        group.status = "closed"
        group.closed_at = utcnow()
        await self.db.commit()
        others = [uid for uid in group.member_ids if uid != user.id]
        await NotificationsService(self.db).notify_group(group, "closed", others)
        return await self.progress(group_id, user)

    async def revealed_pairs(self, group_id: uuid.UUID, user: User) -> RevealEntity:
        group = await self._member_group(group_id, user)
        if not group.is_revealed or group.revealed_at is None:
            raise AppError("not_revealed", 409)
        assignments = await self.draws_repository.assignments(group_id)
        pairs = [(a, pair_cipher.decrypt_recipient(group_id, a.recipient_token)) for a in assignments]
        users = await self.users_repository.get_by_ids([a.giver_id for a, _ in pairs] + [r for _, r in pairs])
        return RevealEntity(
            group_id=str(group_id),
            revealed_at=group.revealed_at,
            pairs=[
                RevealedPairEntity(
                    giver=UsersService.profile_of(users.get(a.giver_id), a.giver_id),
                    recipient=UsersService.profile_of(users.get(recipient), recipient),
                    gift_purchased=a.gift_purchased,
                    gift_received=a.gift_received,
                )
                for a, recipient in pairs
            ],
        )

    async def scheduler_tick(self) -> None:
        today = settings.today()
        for group_id in await self.groups_repository.due_for_draw(today):
            try:
                await self.run_draw(group_id, None, "schedule")
                logger.info("Scheduled draw done for group %s", group_id)
            except AppError as exc:
                logger.info("Scheduled draw for group %s not possible: %s", group_id, exc.code)
        for group_id in await self.groups_repository.waiting_for_reveal(today):
            await self.maybe_reveal(group_id)
