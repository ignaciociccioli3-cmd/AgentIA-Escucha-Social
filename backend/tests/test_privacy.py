from app.privacy.anonymizer import anonymize_text, hash_external_id


def test_anonymize_text_removes_common_personal_data() -> None:
    text = (
        "Escribime a vecino@example.com o al 11 2345 6789. "
        "DNI 30111222. Calle Falsa 123. https://example.com/perfil"
    )

    anonymized = anonymize_text(text)

    assert "vecino@example.com" not in anonymized
    assert "11 2345 6789" not in anonymized
    assert "30111222" not in anonymized
    assert "Calle Falsa 123" not in anonymized
    assert "https://example.com" not in anonymized
    assert "[EMAIL]" in anonymized
    assert "[PHONE]" in anonymized
    assert "[DNI]" in anonymized
    assert "[ADDRESS]" in anonymized
    assert "[URL]" in anonymized


def test_hash_external_id_is_stable_and_salt_dependent() -> None:
    first = hash_external_id("comment-1", "salt-a")
    second = hash_external_id("comment-1", "salt-a")
    third = hash_external_id("comment-1", "salt-b")

    assert first == second
    assert first != third
    assert "comment-1" not in first
