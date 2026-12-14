import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_claims
from app.db.mongo import get_db
from app.main import app
from fakes import seeded_db

client = TestClient(app)
PREFIX = "/api/v1"


def test_health_returns_standard_envelope():
    res = client.get(f"{PREFIX}/health")
    body = res.json()
    assert res.status_code == 200
    assert body["success"] is True
    assert body["error"] is None
    assert body["data"]["status"] == "ok"


def test_unknown_route_uses_error_format():
    res = client.get(f"{PREFIX}/does-not-exist")
    body = res.json()
    assert res.status_code == 404
    assert body["success"] is False
    assert body["data"] is None
    assert body["error"]["code"] == "not_found"


def test_echo_accepts_valid_message():
    res = client.post(f"{PREFIX}/echo", json={"message": "hello axiom"})
    data = res.json()["data"]
    assert res.status_code == 200
    assert data == {"message": "hello axiom", "length": 11}


def test_echo_rejects_blank_message():
    res = client.post(f"{PREFIX}/echo", json={"message": "   "})
    body = res.json()
    assert res.status_code == 422
    assert body["error"]["code"] == "validation_error"
    assert body["error"]["details"][0]["field"] == "message"


def test_providers_list_has_five(authed):
    res = client.get(f"{PREFIX}/providers")
    assert res.status_code == 200
    assert len(res.json()["data"]) == 5


def test_provider_not_found(authed):
    res = client.get(f"{PREFIX}/providers/nope")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "not_found"


def test_usage_accepts_days_in_range(authed):
    res = client.get(f"{PREFIX}/usage", params={"days": 15})
    data = res.json()["data"]
    assert res.status_code == 200
    assert data["days"] == 15
    assert len(data["points"]) == 15


def test_usage_rejects_days_out_of_range(authed):
    res = client.get(f"{PREFIX}/usage", params={"days": 500})
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "validation_error"


def test_alerts_filter_by_severity(authed):
    res = client.get(f"{PREFIX}/alerts", params={"severity": "warning"})
    alerts = res.json()["data"]["alerts"]
    assert res.status_code == 200
    assert len(alerts) == 2
    assert all(a["severity"] == "warning" for a in alerts)


def test_overview_has_all_sections(authed):
    data = client.get(f"{PREFIX}/overview").json()["data"]
    assert data["stats"]
    assert data["provider_health"]
    assert data["recent_activity"]


def test_cors_allows_frontend_origin():
    res = client.options(
        f"{PREFIX}/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert res.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_cors_blocks_unknown_origin():
    res = client.options(
        f"{PREFIX}/health",
        headers={
            "Origin": "http://evil.example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert "access-control-allow-origin" not in res.headers


@pytest.fixture
def authed():
    """Pretends a user is signed in, for tests of protected endpoints."""
    app.dependency_overrides[get_claims] = lambda: {"sub": "test-user", "email": "t@example.com"}
    app.dependency_overrides[get_db] = seeded_db
    yield
    app.dependency_overrides.pop(get_claims, None)
    app.dependency_overrides.pop(get_db, None)


@pytest.mark.parametrize(
    "path", ["/overview", "/providers", "/providers/groq", "/usage", "/alerts"]
)
def test_data_endpoints_require_auth(path):
    res = client.get(f"{PREFIX}{path}")
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "unauthorized"


def test_public_endpoints_need_no_token():
    assert client.get(f"{PREFIX}/health").status_code == 200
    assert client.post(f"{PREFIX}/echo", json={"message": "hi"}).status_code == 200


def test_providers_start_disconnected(authed):
    providers = client.get(f"{PREFIX}/providers").json()["data"]
    assert [p["id"] for p in providers] == ["groq", "gemini", "openrouter", "openai", "anthropic"]
    assert all(p["status"] == "disconnected" for p in providers)
