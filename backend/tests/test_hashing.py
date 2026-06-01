from app.privacy.hashing import hash_irreversible


def test_hash_irreversible_is_stable_and_not_plaintext() -> None:
    first = hash_irreversible("user-123", "salt")
    second = hash_irreversible("user-123", "salt")

    assert first == second
    assert "user-123" not in first
    assert first != hash_irreversible("user-123", "other-salt")

