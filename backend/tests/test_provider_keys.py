from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.deps import get_claims
from app.api.routes import providers as providers_routes
from app.core.config import get_settings
from app.core.crypto import decrypt_secret, generate_key
from app.db.mongo import get_db
from app.main import app
from app.services import model_registry
from app.services.provider_check import CheckResult, CheckStatus
from fakes import default_listing, seeded_db

client = TestClient(app)
PREFIX = "/api/v1/providers"
KEY = "gsk_test_abcdefghijklmnop1234"
OTHER_KEY = "gsk_other_zyxwvutsrqponm9876"


@pytest.fixture(autouse=True)
def master_key(monkeypatch):
    monkeypatch.setattr(get_settings(), "encryption_key", SecretStr(generate_key()))


@pytest.fixture
def world(monkeypatch):
    """A fake database, a switchable signed-in user, and a controllable provider check."""
    w = SimpleNamespace(
        db=seeded_db(),
        user="user-a",
        calls=[],
        next_status=CheckStatus.VALID,
        list_calls=[],
        listing=default_listing(),
    )

    async def fake_check(provider_id, api_key, **kwargs):
        w.calls.append((provider_id, api_key))
        return CheckResult(w.next_status, f"{w.next_status.value} message")

    async def fake_list_models(provider_id, api_key, **kwargs):
        w.list_calls.append((provider_id, api_key))
        return w.listing

    monkeypatch.setattr(providers_routes, "check_key", fake_check)
    monkeypatch.setattr(model_registry, "list_models", fake_list_models)
    app.dependency_overrides[get_db] = lambda: w.db
    app.dependency_overrides[get_claims] = lambda: {"sub": w.user}
    yield w
    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_claims, None)


def put(key=KEY, provider="groq"):
    return client.put(f"{PREFIX}/{provider}/key", json={"api_key": key})


def recheck(provider="groq"):
    return client.post(f"{PREFIX}/{provider}/key/test")


def stored(world):
    return world.db["api_keys"].docs


def providers_by_id():
    return {p["id"]: p for p in client.get(PREFIX).json()["data"]}


def test_connecting_requires_a_signed_in_user():
    res = client.put(f"{PREFIX}/groq/key", json={"api_key": KEY})
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "unauthorized"


def test_connect_stores_the_key_encrypted_and_never_returns_it(world):
    res = put()
    data = res.json()["data"]

    assert res.status_code == 200
    assert data["status"] == "connected"
    assert data["key_hint"] == "••••1234"
    assert KEY not in res.text

    doc = stored(world)[0]
    assert doc["user_id"] == "user-a"
    assert doc["provider_id"] == "groq"
    assert doc["encrypted_key"].startswith("v1.")
    assert KEY not in doc["encrypted_key"]
    assert decrypt_secret(doc["encrypted_key"], user_id="user-a", provider_id="groq") == KEY
    assert world.calls == [("groq", KEY)]


def test_a_key_the_provider_rejects_is_not_stored(world):
    world.next_status = CheckStatus.INVALID
    res = put()
    body = res.json()

    assert res.status_code == 422
    assert body["error"]["code"] == "invalid_api_key"
    assert KEY not in res.text
    assert stored(world) == []


@pytest.mark.parametrize(
    "status,http,code",
    [
        (CheckStatus.FORBIDDEN, 422, "api_key_forbidden"),
        (CheckStatus.RATE_LIMITED, 429, "provider_rate_limited"),
        (CheckStatus.PROVIDER_ERROR, 502, "provider_unavailable"),
        (CheckStatus.UNEXPECTED, 502, "provider_unavailable"),
        (CheckStatus.NETWORK_ERROR, 502, "provider_unreachable"),
    ],
)
def test_failed_checks_map_to_clear_errors(world, status, http, code):
    world.next_status = status
    res = put()

    assert res.status_code == http
    assert res.json()["error"]["code"] == code
    assert KEY not in res.text
    assert stored(world) == []


def test_unknown_provider_is_not_found_and_never_contacted(world):
    res = put(provider="nope")
    assert res.status_code == 404
    assert world.calls == []


@pytest.mark.parametrize("bad_key", ["short", "has space inside1"])
def test_malformed_key_is_rejected_without_contacting_the_provider(world, bad_key):
    res = put(key=bad_key)
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "invalid_api_key"
    assert world.calls == []
    assert stored(world) == []


def test_provider_list_shows_each_users_own_status(world):
    put()
    mine = providers_by_id()
    assert mine["groq"]["status"] == "connected"
    assert mine["groq"]["key_hint"] == "••••1234"
    assert mine["openai"]["status"] == "disconnected"

    world.user = "user-b"
    theirs = providers_by_id()
    assert all(p["status"] == "disconnected" and p["key_hint"] is None for p in theirs.values())


def test_provider_list_never_contains_secrets(world):
    put()
    text = client.get(PREFIX).text
    assert KEY not in text
    assert "encrypted" not in text


def test_a_user_cannot_delete_someone_elses_key(world):
    put()
    world.user = "user-b"
    assert client.delete(f"{PREFIX}/groq/key").status_code == 404

    world.user = "user-a"
    assert len(stored(world)) == 1


def test_delete_removes_the_key(world):
    put()
    res = client.delete(f"{PREFIX}/groq/key")

    assert res.status_code == 200
    assert res.json()["data"]["status"] == "disconnected"
    assert stored(world) == []
    assert client.delete(f"{PREFIX}/groq/key").status_code == 404


def test_reconnecting_replaces_the_key(world):
    put()
    created = stored(world)[0]["created_at"]
    put(key=OTHER_KEY)

    assert len(stored(world)) == 1
    doc = stored(world)[0]
    assert doc["key_hint"] == "••••9876"
    assert doc["created_at"] == created
    assert decrypt_secret(doc["encrypted_key"], user_id="user-a", provider_id="groq") == OTHER_KEY


def test_recheck_uses_the_decrypted_key_and_keeps_a_valid_key_connected(world):
    put()
    data = recheck().json()["data"]

    assert data["ok"] is True
    assert data["provider"]["status"] == "connected"
    assert world.calls[-1] == ("groq", KEY)
    assert KEY not in str(data)


def test_recheck_marks_a_rejected_key_invalid_and_reconnecting_fixes_it(world):
    put()
    world.next_status = CheckStatus.INVALID
    data = recheck().json()["data"]

    assert data["ok"] is False
    assert data["check_status"] == "invalid"
    assert data["provider"]["status"] == "invalid"
    assert providers_by_id()["groq"]["status"] == "invalid"

    world.next_status = CheckStatus.VALID
    put(key=OTHER_KEY)
    assert providers_by_id()["groq"]["status"] == "connected"


def test_recheck_with_a_temporary_problem_leaves_the_status_alone(world):
    put()
    world.next_status = CheckStatus.RATE_LIMITED
    data = recheck().json()["data"]

    assert data["ok"] is False
    assert data["provider"]["status"] == "connected"
    assert stored(world)[0]["last_check_status"] == "rate_limited"


def test_recheck_without_a_saved_key_is_not_found(world):
    assert recheck().status_code == 404


def test_an_unreadable_saved_key_returns_a_conflict(world):
    put()
    stored(world)[0]["encrypted_key"] = "v1.garbage"
    res = recheck()

    assert res.status_code == 409
    assert res.json()["error"]["code"] == "key_unreadable"


def test_a_stored_key_is_bound_to_its_owner(world):
    put()
    world.user = "user-b"
    put(key=OTHER_KEY)

    a_doc = next(d for d in stored(world) if d["user_id"] == "user-a")
    b_doc = next(d for d in stored(world) if d["user_id"] == "user-b")
    b_doc["encrypted_key"] = a_doc["encrypted_key"]  # someone moves A's value into B's record

    res = recheck()
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "key_unreadable"


def test_validation_errors_never_echo_the_submitted_value(world):
    res = client.put(f"{PREFIX}/groq/key", json={"api_key": {"nested": KEY}})

    assert res.status_code == 422
    assert res.json()["error"]["code"] == "validation_error"
    assert KEY not in res.text
    assert world.calls == []


def test_every_failure_status_has_an_http_mapping():
    missing = [s for s in CheckStatus if s is not CheckStatus.VALID and s not in providers_routes.CHECK_ERRORS]
    assert missing == []
