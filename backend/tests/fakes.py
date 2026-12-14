"""A tiny in-memory stand-in for the MongoDB database, so tests never touch Atlas."""

import asyncio
from types import SimpleNamespace

from app.db import providers as providers_repo
from app.services.model_listing import ListResult, ModelInfo
from app.services.provider_check import CheckStatus


def _matches(doc: dict, flt: dict | None) -> bool:
    return all(doc.get(key) == value for key, value in (flt or {}).items())


class FakeCursor:
    def __init__(self, docs):
        self._docs = list(docs)

    def sort(self, key, direction=1):
        # Accepts either sort("field", 1) or sort([("a", 1), ("b", 1)]) like pymongo.
        keys = key if isinstance(key, list) else [(key, direction)]
        for field, order in reversed(keys):
            self._docs.sort(key=lambda d, f=field: d.get(f), reverse=order == -1)
        return self

    async def to_list(self, length=None):
        return [dict(d) for d in self._docs]


class FakeCollection:
    def __init__(self):
        self.docs: list[dict] = []

    def find(self, flt=None, projection=None):
        return FakeCursor(d for d in self.docs if _matches(d, flt))

    async def find_one(self, flt=None, projection=None):
        for doc in self.docs:
            if _matches(doc, flt):
                return dict(doc)
        return None

    async def update_one(self, flt, update, upsert=False):
        for doc in self.docs:
            if _matches(doc, flt):
                doc.update(update.get("$set", {}))
                return
        if upsert:
            doc = dict(flt)
            doc.update(update.get("$setOnInsert", {}))
            doc.update(update.get("$set", {}))
            self.docs.append(doc)

    async def insert_many(self, docs):
        self.docs.extend(dict(d) for d in docs)

    async def delete_one(self, flt):
        for index, doc in enumerate(self.docs):
            if _matches(doc, flt):
                del self.docs[index]
                return SimpleNamespace(deleted_count=1)
        return SimpleNamespace(deleted_count=0)

    async def delete_many(self, flt):
        before = len(self.docs)
        self.docs = [d for d in self.docs if not _matches(d, flt)]
        return SimpleNamespace(deleted_count=before - len(self.docs))

    async def create_index(self, *args, **kwargs):
        return None


class FakeDB:
    def __init__(self):
        self.collections: dict[str, FakeCollection] = {}

    def __getitem__(self, name: str) -> FakeCollection:
        return self.collections.setdefault(name, FakeCollection())


def seeded_db() -> FakeDB:
    """A fake database with the five providers already seeded."""
    db = FakeDB()
    asyncio.run(providers_repo.seed(db))
    return db


def default_listing() -> ListResult:
    """What the fake provider 'returns' when the app asks for its model list."""
    return ListResult(
        CheckStatus.VALID,
        "Models loaded.",
        [ModelInfo("m-a", "Model A", 1000, 100), ModelInfo("m-b", "Model B")],
    )
