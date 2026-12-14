from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_claims
from app.db.mongo import get_db
from app.main import app

client = TestClient(app)
URL = "/api/v1/users/me"


class FakeCollection:
    async def find_one_and_update(self, flt, update, **kwargs):
        return {
            "uid": flt["uid"],
            "email": "t@example.com",
            "display_name": update["$set"]["display_name"],
            "created_at": datetime.now(UTC),
        }


class FakeDB:
    def __getitem__(self, name):
        return FakeCollection()


@pytest.fixture
def signed_in():
    """Pretends a user is signed in and replaces the database with a fake one."""
    app.dependency_overrides[get_claims] = lambda: {"sub": "test-user", "email": "t@example.com"}
    app.dependency_overrides[get_db] = lambda: FakeDB()
    yield
    app.dependency_overrides.pop(get_claims, None)
    app.dependency_overrides.pop(get_db, None)


def test_update_requires_auth():
    res = client.patch(URL, json={"display_name": "New Name"})
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "unauthorized"


def test_update_changes_and_trims_name(signed_in):
    res = client.patch(URL, json={"display_name": "  New Name  "})
    body = res.json()
    assert res.status_code == 200
    assert body["success"] is True
    assert body["data"]["display_name"] == "New Name"


def test_update_rejects_blank_name(signed_in):
    res = client.patch(URL, json={"display_name": "   "})
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "validation_error"


def test_update_rejects_too_long_name(signed_in):
    res = client.patch(URL, json={"display_name": "x" * 81})
    assert res.status_code == 422


def test_update_rejects_missing_field(signed_in):
    res = client.patch(URL, json={})
    assert res.status_code == 422
