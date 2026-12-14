from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.deps import get_claims
from app.api.routes import providers as providers_routes
from app.core.config import get_settings
from app.core.crypto import generate_key
from app.db.mongo import get_db
from app.main import app
from app.services import model_registry
from app.services.model_listing import ListResult, ModelInfo
from app.services.provider_check import CheckResult, CheckStatus
from fakes import default_listing, seeded_db

client = TestClient(app)
API = "/api/v1"
KEY = "gsk_test_abcdefghijklmnop1234"


@pytest.fixture(autouse=True)
def master_key(monkeypatch):
    monkeypatch.setattr(get_settings(), "encryption_key", SecretStr(generate_key()))


@pytest.fixture
def world(monkeypatch):
    """A fake database, a switchable signed-in user, and a controllable provider."""
    w = SimpleNamespace(db=seeded_db(), user="user-a", list_calls=[], listing=default_listing())

    async def fake_check(provider_id, api_key, **kwargs):
        return CheckResult(CheckStatus.VALID, "valid message")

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


def connect(provider="groq", key=KEY):
    return client.put(f"{API}/providers/{provider}/key", json={"api_key": key})


def refresh(provider="groq"):
    return client.post(f"{API}/providers/{provider}/models/refresh")


def my_models(provider=None):
    params = {"provider": provider} if provider else None
    return client.get(f"{API}/models", params=params)


def model_ids(provider=None):
    return [m["model_id"] for m in my_models(provider).json()["data"]]


def test_the_model_list_requires_a_signed_in_user():
    assert client.get(f"{API}/models").status_code == 401
    assert client.post(f"{API}/providers/groq/models/refresh").status_code == 401


def test_connecting_a_provider_loads_its_models(world):
    data = connect().json()["data"]

    assert data["model_count"] == 2
    assert world.list_calls == [("groq", KEY)]

    models = my_models().json()["data"]
    assert [m["model_id"] for m in models] == ["m-a", "m-b"]
    assert models[0]["provider_id"] == "groq"
    assert models[0]["name"] == "Model A"
    assert models[0]["context_window"] == 1000
    assert models[0]["max_output_tokens"] == 100
    assert models[1]["context_window"] is None


def test_connecting_still_works_when_the_model_list_cannot_be_loaded(world):
    world.listing = ListResult(CheckStatus.PROVIDER_ERROR, "provider is down")
    res = connect()

    assert res.status_code == 200
    assert res.json()["data"]["status"] == "connected"
    assert res.json()["data"]["model_count"] == 0
    assert model_ids() == []


def test_each_user_sees_only_their_own_models(world):
    connect()
    assert model_ids() == ["m-a", "m-b"]

    world.user = "user-b"
    assert model_ids() == []
    providers = client.get(f"{API}/providers").json()["data"]
    assert all(p["model_count"] == 0 for p in providers)


def test_models_can_be_filtered_by_provider(world):
    connect("groq")
    connect("openai")

    assert len(my_models().json()["data"]) == 4
    only_openai = my_models("openai").json()["data"]
    assert len(only_openai) == 2
    assert {m["provider_id"] for m in only_openai} == {"openai"}
    assert my_models("nope").status_code == 404


def test_refresh_replaces_the_list(world):
    connect()
    world.listing = ListResult(CheckStatus.VALID, "ok", [ModelInfo("m-c", "Model C")])
    res = refresh()

    assert res.status_code == 200
    assert res.json()["data"]["count"] == 1
    assert res.json()["data"]["provider"]["model_count"] == 1
    assert model_ids() == ["m-c"]  # models that disappeared are removed


def test_reconnecting_replaces_the_list(world):
    connect()
    world.listing = ListResult(CheckStatus.VALID, "ok", [ModelInfo("m-z", "Model Z")])
    connect()
    assert model_ids() == ["m-z"]


@pytest.mark.parametrize(
    "status,http,code",
    [
        (CheckStatus.INVALID, 422, "invalid_api_key"),
        (CheckStatus.FORBIDDEN, 422, "api_key_forbidden"),
        (CheckStatus.RATE_LIMITED, 429, "provider_rate_limited"),
        (CheckStatus.PROVIDER_ERROR, 502, "provider_unavailable"),
        (CheckStatus.NETWORK_ERROR, 502, "provider_unreachable"),
    ],
)
def test_a_failed_refresh_reports_the_error_and_keeps_the_old_list(world, status, http, code):
    connect()
    world.listing = ListResult(status, "something went wrong")
    res = refresh()

    assert res.status_code == http
    assert res.json()["error"]["code"] == code
    assert model_ids() == ["m-a", "m-b"]


def test_refresh_without_a_saved_key_is_not_found(world):
    assert refresh().status_code == 404
    assert world.list_calls == []


def test_a_user_cannot_refresh_using_someone_elses_key(world):
    connect()
    world.user = "user-b"
    assert refresh().status_code == 404
    assert world.list_calls == [("groq", KEY)]  # only the original connect called the provider


def test_refresh_with_an_unreadable_key_returns_a_conflict(world):
    connect()
    world.db["api_keys"].docs[0]["encrypted_key"] = "v1.garbage"
    res = refresh()

    assert res.status_code == 409
    assert res.json()["error"]["code"] == "key_unreadable"


def test_disconnecting_removes_the_models(world):
    connect()
    assert client.delete(f"{API}/providers/groq/key").status_code == 200
    assert model_ids() == []


def test_registry_rows_belong_to_the_user_and_hold_no_secrets(world):
    res = connect()
    rows = world.db["models"].docs

    assert rows and all(r["user_id"] == "user-a" for r in rows)
    assert KEY not in str(rows)
    assert "encrypted" not in str(rows)
    assert KEY not in my_models().text
    assert KEY not in res.text
