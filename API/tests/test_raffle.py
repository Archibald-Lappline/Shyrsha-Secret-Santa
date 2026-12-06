import random
import uuid

import pytest

from app.infrastructure.pair_cipher import PairCipher
from app.infrastructure.raffle import RaffleError, compute_assignments


@pytest.mark.parametrize("size", [2, 3, 4, 7, 30, 100])
def test_every_assignment_is_a_valid_permutation(size):
    people = list(range(size))
    for seed in range(20):
        result = compute_assignments(people, [], rng=random.Random(seed))
        assert sorted(result) == people
        assert sorted(result.values()) == people
        assert all(g != r for g, r in result.items())
        if size >= 3:
            assert all(result[r] != g for g, r in result.items()), "no two people simply swap gifts"


def test_exceptions_are_respected_both_ways():
    people = ["anna", "boris", "vera", "gleb", "dina"]
    exceptions = [("anna", "boris"), ("vera", "gleb")]
    for seed in range(50):
        result = compute_assignments(people, exceptions, rng=random.Random(seed))
        for a, b in exceptions:
            assert result[a] != b and result[b] != a


def test_results_vary():
    people = list(range(6))
    seen = {tuple(sorted(compute_assignments(people, [], rng=random.Random(s)).items())) for s in range(40)}
    assert len(seen) > 5


def test_need_two():
    with pytest.raises(RaffleError) as err:
        compute_assignments(["solo"], [])
    assert err.value.reason == "need_at_least_two"


def test_blocked_person_is_named():
    with pytest.raises(RaffleError) as err:
        compute_assignments(["a", "b", "c"], [("a", "b"), ("a", "c")])
    assert err.value.reason == "no_valid_recipient" and err.value.blocked_user_id == "a"


def test_hall_violation_is_detected():
    with pytest.raises(RaffleError) as err:
        compute_assignments(["a", "b", "c", "d"], [("a", "b"), ("a", "c"), ("b", "c")])
    assert err.value.reason == "exceptions_conflict"


def test_two_people_swap():
    assert compute_assignments(["x", "y"], []) == {"x": "y", "y": "x"}


def test_pair_cipher_round_trip_and_binding():
    from cryptography.fernet import Fernet

    cipher = PairCipher(Fernet.generate_key().decode(), "k" * 40)
    group, other_group, user = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    token = cipher.encrypt_recipient(group, user)
    assert str(user) not in token
    assert cipher.decrypt_recipient(group, token) == user
    with pytest.raises(ValueError):
        cipher.decrypt_recipient(other_group, token)
    assert cipher.lookup(group, user) == cipher.lookup(group, user) != cipher.lookup(other_group, user)

    old_key, new_key = Fernet.generate_key().decode(), Fernet.generate_key().decode()
    old = PairCipher(old_key, "k" * 40).encrypt_recipient(group, user)
    assert PairCipher(f"{new_key},{old_key}", "k" * 40).decrypt_recipient(group, old) == user
