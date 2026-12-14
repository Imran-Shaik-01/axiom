import pytest
from fastapi.testclient import TestClient
from pymongo.errors import ServerSelectionTimeoutError

from app.api.deps import get_claims
from app.db.mongo import get_db
from app.main import app

client = TestClient(app)


class BrokenCollection:
    async def find_one_and_update(self, *args, **kwargs):
        raise ServerSelectionTimeoutError("cannot reach the cluster")


class BrokenDB:
    def __getitem__(self, name):
        return BrokenCollection()


@pytest.fixture
def broken_database():
    app.dependency_overrides[get_claims] = lambda: {"sub": "test-user", "email": "t@example.com"}
    app.dependency_overrides[get_db] = lambda: BrokenDB()
    yield
    app.dependency_overrides.pop(get_claims, None)
    app.dependency_overrides.pop(get_db, None)


def test_database_outage_returns_503(broken_database):
    res = client.patch("/api/v1/users/me", json={"display_name": "New Name"})
    body = res.json()
    assert res.status_code == 503
    assert body["success"] is False
    assert body["error"]["code"] == "database_unavailable"
