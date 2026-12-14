from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.deps import get_claims
from app.api.routes import models as models_routes
from app.api.routes import providers as providers_routes
from app.core.config import get_settings
from app.core.crypto import generate_key
from app.db.mongo import get_db
from app.main import app
from app.services import model_registry
from app.services.llm import GenerationResult, GenerationSettings
from app.services.model_listing import ListResult, ModelInfo
from app.services.provider_check import CheckResult, CheckStatus
from fakes import default_listing, seeded_db

client = TestClient(app)
API = "/api/v1"
KEY = "gsk_test_abcdefghijklmnop1234"


def ok_result() -> GenerationResult:
    return GenerationResult(
        CheckStatus.VALID, "Model call successful.", text="I am working.",
        input_tokens=5, output_tokens=4, latency_ms=120,
    )


@pytest.fixture(autouse=True)
def master_key(monkeypatch):
    monkeypatch.setattr(get_settings(), "encryption_key", SecretStr(generate_key()))


@pytest.fixture
def world(monkeypatch):
    """A fake database, a switchable signed-in user, and a controllable provider and model."""
    w = SimpleNamespace(
        db=seeded_db(), user="user-a", listing=default_listing(), outcome=ok_result(), generate_calls=[]
    )

    async def fake_check(provider_id, api_key, **kwargs):
        return CheckResult(CheckStatus.VALID, "valid message")

    async def fake_list_models(provider_id, api_key, **kwargs):
        return w.listing

    async def fake_generate(provider_id, model_id, api_key, messages, settings=None, **kwargs):
        w.generate_calls.append(
            SimpleNamespace(provider=provider_id, model=model_id, key=api_key, messages=messages, settings=settings)
        )
        return w.outcome

    monkeypatch.setattr(providers_routes, "check_key", fake_check)
    monkeypatch.setattr(model_registry, "list_models", fake_list_models)
    monkeypatch.setattr(models_routes, "generate", fake_generate)
    app.dependency_overrides[get_db] = lambda: w.db
    app.dependency_overrides[get_claims] = lambda: {"sub": w.user}
    yield w
    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_claims, None)


def connect(provider="groq"):
    return client.put(f"{API}/providers/{provider}/key", json={"api_key": KEY})


def call_test(provider="groq", model="m-a", **extra):
    return client.post(f"{API}/models/test", json={"provider_id": provider, "model_id": model, **extra})


def save_settings(provider="groq", model="m-a", **values):
    return client.put(f"{API}/models/settings", json={"provider_id": provider, "model_id": model, **values})


def entries(provider=None):
    params = {"provider": provider} if provider else None
    return client.get(f"{API}/models", params=params).json()["data"]


def entry(provider="groq", model="m-a"):
    return next(e for e in entries() if e["provider_id"] == provider and e["model_id"] == model)


def age_tests(world):
    """Pretends the last test happened a minute ago, so the cooldown has passed."""
    for doc in world.db["models"].docs:
        if "tested_at" in doc:
            doc["tested_at"] = datetime.now(UTC) - timedelta(seconds=60)


def test_the_model_endpoints_require_a_signed_in_user():
    assert client.post(f"{API}/models/test", json={"provider_id": "groq", "model_id": "m-a"}).status_code == 401
    assert client.put(f"{API}/models/settings", json={"provider_id": "groq", "model_id": "m-a"}).status_code == 401


# ---- testing a model -----------------------------------------------------------------


def test_a_successful_test_returns_the_reply_and_is_recorded(world):
    connect()
    res = call_test()
    data = res.json()["data"]

    assert res.status_code == 200
    assert data["ok"] is True
    assert data["status"] == "valid"
    assert data["reply"] == "I am working."
    assert (data["input_tokens"], data["output_tokens"], data["latency_ms"]) == (5, 4, 120)
    assert data["model"]["test_status"] == "valid"

    listed = entry()
    assert listed["test_status"] == "valid"
    assert listed["tested_at"] is not None
    assert listed["test_latency_ms"] == 120
    assert entry(model="m-b")["test_status"] is None  # untested models stay untested


def test_the_decrypted_key_and_a_short_prompt_reach_the_model(world):
    connect()
    call_test()

    call = world.generate_calls[0]
    assert (call.provider, call.model, call.key) == ("groq", "m-a", KEY)
    assert len(call.messages) == 1 and call.messages[0].role == "user"
    assert call.settings == GenerationSettings(None, None)


def test_the_response_never_contains_the_key_or_the_stored_secret(world):
    connect()
    res = call_test()
    assert KEY not in res.text
    assert "encrypted" not in res.text


def test_saved_settings_are_used_when_the_request_omits_them(world):
    connect()
    save_settings(temperature=0.4, max_output_tokens=50)
    call_test()
    assert world.generate_calls[0].settings == GenerationSettings(0.4, 50)


def test_values_in_the_request_override_saved_ones_field_by_field(world):
    connect()
    save_settings(temperature=0.4, max_output_tokens=50)
    call_test(temperature=1.0)
    assert world.generate_calls[0].settings == GenerationSettings(1.0, 50)


@pytest.mark.parametrize(
    "status",
    [CheckStatus.INVALID, CheckStatus.MODEL_NOT_FOUND, CheckStatus.RATE_LIMITED,
     CheckStatus.PROVIDER_ERROR, CheckStatus.BAD_REQUEST, CheckStatus.NETWORK_ERROR,
     CheckStatus.TIMEOUT],
)
def test_failures_are_reported_in_the_body_and_recorded(world, status):
    connect()
    world.outcome = GenerationResult(status, "something went wrong", latency_ms=50)
    res = call_test()
    data = res.json()["data"]

    assert res.status_code == 200
    assert data["ok"] is False
    assert data["status"] == status.value
    assert data["reply"] is None
    assert entry()["test_status"] == status.value


def test_only_a_rejected_key_marks_the_provider_as_needing_attention(world):
    connect()
    world.outcome = GenerationResult(CheckStatus.RATE_LIMITED, "slow down")
    call_test()
    provider = client.get(f"{API}/providers/groq").json()["data"]
    assert provider["status"] == "connected"

    age_tests(world)
    world.outcome = GenerationResult(CheckStatus.INVALID, "bad key")
    call_test()
    provider = client.get(f"{API}/providers/groq").json()["data"]
    assert provider["status"] == "invalid"


def test_a_model_that_is_not_in_the_registry_is_not_found_and_never_called(world):
    connect()
    assert call_test(model="made-up-model").status_code == 404
    assert world.generate_calls == []


def test_an_unknown_provider_is_not_found(world):
    assert call_test(provider="nope").status_code == 404
    assert world.generate_calls == []


def test_a_provider_without_a_saved_key_cannot_be_tested(world):
    connect()
    world.db["api_keys"].docs.clear()
    assert call_test().status_code == 404
    assert world.generate_calls == []


def test_an_unreadable_saved_key_returns_a_conflict(world):
    connect()
    world.db["api_keys"].docs[0]["encrypted_key"] = "v1.garbage"
    res = call_test()
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "key_unreadable"
    assert world.generate_calls == []


def test_testing_the_same_model_twice_in_a_row_is_rate_limited(world):
    connect()
    assert call_test().status_code == 200

    again = call_test()
    assert again.status_code == 429
    assert again.json()["error"]["code"] == "model_test_cooldown"
    assert len(world.generate_calls) == 1

    age_tests(world)
    assert call_test().status_code == 200
    assert len(world.generate_calls) == 2


def test_another_users_models_cannot_be_tested(world):
    connect()
    world.user = "user-b"
    assert call_test().status_code == 404
    assert world.generate_calls == []


# ---- validation --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "bad",
    [{"temperature": 3}, {"temperature": -1}, {"max_output_tokens": 0}, {"max_output_tokens": 70000}, {"provider_id": ""}],
)
def test_out_of_range_values_are_rejected(world, bad):
    connect()
    res = call_test(**bad)
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "validation_error"
    assert world.generate_calls == []


def test_anthropic_temperatures_above_one_are_rejected(world):
    connect("anthropic")
    for res in (call_test("anthropic", temperature=1.5), save_settings("anthropic", temperature=1.5)):
        assert res.status_code == 422
        assert res.json()["error"]["code"] == "invalid_settings"
    assert call_test("anthropic", temperature=1.0).status_code == 200


def test_an_output_limit_above_the_models_own_limit_is_rejected(world):
    connect()  # model m-a reports a limit of 100 tokens
    too_high = save_settings(max_output_tokens=101)
    assert too_high.status_code == 422
    assert too_high.json()["error"]["code"] == "invalid_settings"
    assert call_test(max_output_tokens=101).status_code == 422
    assert save_settings(max_output_tokens=100).status_code == 200


# ---- saved settings -----------------------------------------------------------------------


def test_settings_are_saved_and_shown_in_the_model_list(world):
    connect()
    res = save_settings(temperature=0.7, max_output_tokens=60)

    assert res.status_code == 200
    assert res.json()["data"]["settings"] == {"temperature": 0.7, "max_output_tokens": 60}
    assert entry()["settings"] == {"temperature": 0.7, "max_output_tokens": 60}
    assert entry(model="m-b")["settings"] == {"temperature": None, "max_output_tokens": None}


def test_sending_no_values_clears_the_saved_settings(world):
    connect()
    save_settings(temperature=0.7)
    assert save_settings().status_code == 200
    assert entry()["settings"] == {"temperature": None, "max_output_tokens": None}
    assert world.db["model_settings"].docs == []


def test_settings_for_a_model_that_is_not_listed_are_not_found(world):
    connect()
    assert save_settings(model="made-up-model", temperature=0.5).status_code == 404


def test_settings_belong_to_one_user(world):
    connect()
    save_settings(temperature=0.7)
    assert world.db["model_settings"].docs[0]["user_id"] == "user-a"

    world.user = "user-b"
    connect()
    assert entry()["settings"]["temperature"] is None


def test_settings_survive_a_model_list_refresh(world):
    connect()
    save_settings(temperature=0.7)
    assert client.post(f"{API}/providers/groq/models/refresh").status_code == 200
    assert entry()["settings"]["temperature"] == 0.7


def test_disconnecting_a_provider_removes_its_saved_settings(world):
    connect()
    save_settings(temperature=0.7)
    assert client.delete(f"{API}/providers/groq/key").status_code == 200
    assert world.db["model_settings"].docs == []


# ---- test results and refreshes ---------------------------------------------------------


def test_test_results_survive_a_refresh_only_for_models_that_remain(world):
    connect()
    call_test()
    world.listing = ListResult(CheckStatus.VALID, "ok", [ModelInfo("m-a", "Model A"), ModelInfo("m-c", "Model C")])
    assert client.post(f"{API}/providers/groq/models/refresh").status_code == 200

    assert entry(model="m-a")["test_status"] == "valid"
    assert entry(model="m-c")["test_status"] is None

    world.listing = ListResult(CheckStatus.VALID, "ok", [ModelInfo("m-c", "Model C")])
    client.post(f"{API}/providers/groq/models/refresh")
    assert [e["model_id"] for e in entries()] == ["m-c"]
