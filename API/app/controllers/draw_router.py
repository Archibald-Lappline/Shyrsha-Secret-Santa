import uuid

from fastapi import APIRouter

from app.domain.entities.draw import (
    AssignmentEntity,
    DrawResultEntity,
    ProgressEntity,
    RevealEntity,
    StatusUpdateEntity,
)
from app.infrastructure.dependencies import CurrentUser, DbSession
from app.infrastructure.draw_service import DrawService

router = APIRouter()


@router.post(
    "/{group_id}/draw",
    response_model=DrawResultEntity,
    summary="Run the draw (organizer)",
    description="If the draw is impossible, the error code (raffle_*) and the translated message say why.",
)
async def start_draw(group_id: uuid.UUID, user: CurrentUser, db: DbSession) -> DrawResultEntity:
    return await DrawService(db).run_draw(group_id, user, "organizer")


@router.get(
    "/{group_id}/assignment",
    response_model=AssignmentEntity,
    summary="My pair",
    description="Who I give to, and an anonymous pair id for whoever gives to me.",
)
async def my_assignment(group_id: uuid.UUID, user: CurrentUser, db: DbSession) -> AssignmentEntity:
    return await DrawService(db).my_assignment(group_id, user)


@router.put("/{group_id}/assignment/purchased", response_model=AssignmentEntity, summary="I bought the gift")
async def mark_purchased(
    group_id: uuid.UUID, data: StatusUpdateEntity, user: CurrentUser, db: DbSession
) -> AssignmentEntity:
    return await DrawService(db).set_purchased(group_id, data.value, user)


@router.put("/{group_id}/assignment/received", response_model=AssignmentEntity, summary="I received my gift")
async def mark_received(
    group_id: uuid.UUID, data: StatusUpdateEntity, user: CurrentUser, db: DbSession
) -> AssignmentEntity:
    return await DrawService(db).set_received(group_id, data.value, user)


@router.get("/{group_id}/progress", response_model=ProgressEntity, summary="Overall progress (counts, no names)")
async def progress(group_id: uuid.UUID, user: CurrentUser, db: DbSession) -> ProgressEntity:
    return await DrawService(db).progress(group_id, user)


@router.post(
    "/{group_id}/reveal/votes",
    response_model=ProgressEntity,
    summary="Vote to reveal the pairs",
    description="Pairs are revealed on or after the gift day, once a majority voted.",
)
async def vote_reveal(group_id: uuid.UUID, user: CurrentUser, db: DbSession) -> ProgressEntity:
    return await DrawService(db).vote_reveal(group_id, user)


@router.delete("/{group_id}/reveal/votes", response_model=ProgressEntity, summary="Withdraw my vote")
async def withdraw_vote(group_id: uuid.UUID, user: CurrentUser, db: DbSession) -> ProgressEntity:
    return await DrawService(db).withdraw_vote(group_id, user)


@router.post(
    "/{group_id}/reveal",
    response_model=ProgressEntity,
    summary="Reveal the pairs now (organizer)",
    description="Without waiting for the votes or the gift day. Everyone is notified.",
)
async def force_reveal(group_id: uuid.UUID, user: CurrentUser, db: DbSession) -> ProgressEntity:
    return await DrawService(db).force_reveal(group_id, user)


@router.post(
    "/{group_id}/close",
    response_model=ProgressEntity,
    summary="Close the group (organizer, after the reveal)",
    description="The group stays visible as an archive; wish lists, gift statuses and chats become read-only.",
)
async def close_group(group_id: uuid.UUID, user: CurrentUser, db: DbSession) -> ProgressEntity:
    return await DrawService(db).close(group_id, user)


@router.get("/{group_id}/reveal", response_model=RevealEntity, summary="All pairs, after the reveal")
async def revealed_pairs(group_id: uuid.UUID, user: CurrentUser, db: DbSession) -> RevealEntity:
    return await DrawService(db).revealed_pairs(group_id, user)
