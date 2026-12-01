from app.core.security import (
    generate_session_token,
    generate_temporary_password,
    hash_password,
    hash_session_token,
    verify_password,
)


def test_argon2id_password_hashing_and_verification() -> None:
    raw = "StrongPass123!"
    hashed = hash_password(raw)
    assert hashed != raw
    assert hashed.startswith("$argon2id$")
    assert verify_password(raw, hashed) is True
    assert verify_password("WrongPass!", hashed) is False


def test_temporary_password_complexity() -> None:
    pwd = generate_temporary_password(12)
    assert len(pwd) == 12
    assert any(c.islower() for c in pwd)
    assert any(c.isupper() for c in pwd)
    assert any(c.isdigit() for c in pwd)


def test_session_token_hashing_is_deterministic() -> None:
    token = generate_session_token()
    assert len(token) > 20
    assert hash_session_token(token) == hash_session_token(token)
    assert hash_session_token(token) != token
