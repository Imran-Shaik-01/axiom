import asyncio
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from app.core import security
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.main import app

PROJECT = "test-project"
ISSUER = f"https://securetoken.google.com/{PROJECT}"
client = TestClient(app)

_private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_other_private = rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture(autouse=True)
def fake_firebase(monkeypatch):
    # Configure a project and use our test public key instead of fetching Google's.
    monkeypatch.setattr(get_settings(), "firebase_project_id", PROJECT)
    monkeypatch.setattr(security, "_signing_key", lambda token: _private.public_key())


def make_token(private=_private, **overrides) -> str:
    now = int(time.time())
    payload = {
        "iss": ISSUER,
        "aud": PROJECT,
        "sub": "user-123",
        "iat": now,
        "exp": now + 3600,
        "email": "a@example.com",
        **overrides,
    }
    return jwt.encode(payload, private, algorithm="RS256", headers={"kid": "test"})


def verify(token: str) -> dict:
    return asyncio.run(security.verify_firebase_token(token))


def assert_invalid(token: str):
    with pytest.raises(AppError) as exc:
        verify(token)
    assert exc.value.status_code == 401
    assert exc.value.code == "invalid_token"


def test_valid_token_is_accepted():
    claims = verify(make_token())
    assert claims["sub"] == "user-123"
    assert claims["email"] == "a@example.com"


def test_wrong_audience_is_rejected():
    assert_invalid(make_token(aud="some-other-project"))


def test_wrong_issuer_is_rejected():
    assert_invalid(make_token(iss="https://securetoken.google.com/some-other-project"))


def test_expired_token_is_rejected():
    now = int(time.time())
    assert_invalid(make_token(iat=now - 7200, exp=now - 3600))


def test_token_signed_with_another_key_is_rejected():
    assert_invalid(make_token(private=_other_private))


def test_hs256_token_is_rejected():
    now = int(time.time())
    forged = jwt.encode(
        {"iss": ISSUER, "aud": PROJECT, "sub": "user-123", "iat": now, "exp": now + 3600},
        "a-shared-secret-that-is-long-enough-for-hs256",
        algorithm="HS256",
    )
    assert_invalid(forged)


def test_token_without_subject_is_rejected():
    now = int(time.time())
    no_sub = jwt.encode(
        {"iss": ISSUER, "aud": PROJECT, "iat": now, "exp": now + 3600},
        _private,
        algorithm="RS256",
    )
    assert_invalid(no_sub)


def test_me_without_token_returns_unauthorized():
    res = client.get("/api/v1/users/me")
    body = res.json()
    assert res.status_code == 401
    assert body["success"] is False
    assert body["error"]["code"] == "unauthorized"


def test_me_with_garbage_token_returns_invalid_token():
    res = client.get("/api/v1/users/me", headers={"Authorization": "Bearer garbage"})
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "invalid_token"


def test_sync_without_token_returns_unauthorized():
    res = client.post("/api/v1/auth/sync")
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "unauthorized"


def test_auth_not_configured_returns_503(monkeypatch):
    monkeypatch.setattr(get_settings(), "firebase_project_id", "")
    res = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {make_token()}"})
    assert res.status_code == 503
    assert res.json()["error"]["code"] == "auth_not_configured"
