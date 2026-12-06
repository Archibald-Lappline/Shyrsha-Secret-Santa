import random
from collections.abc import Hashable, Iterable, Sequence
from typing import TypeVar

T = TypeVar("T", bound=Hashable)


class RaffleError(Exception):
    def __init__(self, reason: str, blocked_user_id: Hashable | None = None):
        super().__init__(reason)
        self.reason = reason
        self.blocked_user_id = blocked_user_id


def _random_perfect_matching(
    participants: list[T], allowed: dict[T, list[T]], rng: random.Random
) -> dict[T, T] | None:
    order = participants[:]
    rng.shuffle(order)
    adjacency = {p: rng.sample(allowed[p], len(allowed[p])) for p in participants}
    giver_of: dict[T, T] = {}

    def augment(giver: T, seen: set[T]) -> bool:
        for recipient in adjacency[giver]:
            if recipient in seen:
                continue
            seen.add(recipient)
            if recipient not in giver_of or augment(giver_of[recipient], seen):
                giver_of[recipient] = giver
                return True
        return False

    for giver in order:
        if not augment(giver, set()):
            return None
    return {giver: recipient for recipient, giver in giver_of.items()}


def _has_two_cycle(assignment: dict[T, T]) -> bool:
    return any(assignment.get(recipient) == giver for giver, recipient in assignment.items())


def compute_assignments(
    participants: Sequence[T],
    exceptions: Iterable[tuple[T, T]],
    *,
    rng: random.Random | None = None,
    attempts: int = 40,
) -> dict[T, T]:
    people: list[T] = list(dict.fromkeys(participants))
    if len(people) < 2:
        raise RaffleError("need_at_least_two")

    blocked: dict[T, set[T]] = {p: {p} for p in people}
    for a, b in exceptions:
        if a in blocked and b in blocked:
            blocked[a].add(b)
            blocked[b].add(a)

    allowed = {p: [r for r in people if r not in blocked[p]] for p in people}
    for person in people:
        if not allowed[person]:
            raise RaffleError("no_valid_recipient", blocked_user_id=person)

    rng = rng or random.SystemRandom()
    fallback: dict[T, T] | None = None
    for _ in range(attempts):
        assignment = _random_perfect_matching(people, allowed, rng)
        if assignment is None:
            raise RaffleError("exceptions_conflict")
        if len(people) < 3 or not _has_two_cycle(assignment):
            return assignment
        fallback = fallback or assignment
    assert fallback is not None
    return fallback
