"""The model registry: the chat models each user's connected providers offer.

Per user, because what a key can use depends on the account behind it. Every function takes
the owner's user_id (from the verified token) and filters by it. Registry rows hold no
secrets: only model ids, public metadata and the result of the last test call.
"""

from collections import Counter
from datetime import UTC, datetime

from pymongo.asynchronous.database import AsyncDatabase

from app.services.model_listing import ModelInfo

COLLECTION = "models"
TEST_FIELDS = ("test_status", "tested_at", "test_latency_ms")


async def ensure_indexes(db: AsyncDatabase) -> None:
    await db[COLLECTION].create_index(
        [("user_id", 1), ("provider_id", 1), ("model_id", 1)], unique=True
    )


async def replace_provider_models(
    db: AsyncDatabase, user_id: str, provider_id: str, models: list[ModelInfo]
) -> None:
    """Swaps in a freshly fetched list for one provider.

    Models that vanished are removed. Models that are still listed keep the result of
    their last test, so refreshing the list never throws away what was learned by testing.
    """
    now = datetime.now(UTC)
    col = db[COLLECTION]
    scope = {"user_id": user_id, "provider_id": provider_id}

    previous = {
        d["model_id"]: d for d in await col.find(scope, {"_id": 0}).to_list(length=None)
    }

    docs = []
    for m in models:
        doc = {
            **scope,
            "model_id": m.id,
            "name": m.name,
            "context_window": m.context_window,
            "max_output_tokens": m.max_output_tokens,
            "refreshed_at": now,
        }
        old = previous.get(m.id)
        if old:
            for field in TEST_FIELDS:
                if field in old:
                    doc[field] = old[field]
        docs.append(doc)

    await col.delete_many(scope)
    if docs:
        await col.insert_many(docs)


async def get_model(
    db: AsyncDatabase, user_id: str, provider_id: str, model_id: str
) -> dict | None:
    return await db[COLLECTION].find_one(
        {"user_id": user_id, "provider_id": provider_id, "model_id": model_id},
        {"_id": 0, "user_id": 0},
    )


async def set_test_result(
    db: AsyncDatabase,
    user_id: str,
    provider_id: str,
    model_id: str,
    status: str,
    latency_ms: int | None,
) -> None:
    await db[COLLECTION].update_one(
        {"user_id": user_id, "provider_id": provider_id, "model_id": model_id},
        {
            "$set": {
                "test_status": status,
                "tested_at": datetime.now(UTC),
                "test_latency_ms": latency_ms,
            }
        },
    )


async def list_for_user(
    db: AsyncDatabase, user_id: str, provider_id: str | None = None
) -> list[dict]:
    query = {"user_id": user_id}
    if provider_id is not None:
        query["provider_id"] = provider_id
    cursor = db[COLLECTION].find(query, {"_id": 0, "user_id": 0}).sort(
        [("provider_id", 1), ("model_id", 1)]
    )
    return await cursor.to_list(length=None)


async def counts_by_provider(db: AsyncDatabase, user_id: str) -> dict[str, int]:
    cursor = db[COLLECTION].find({"user_id": user_id}, {"_id": 0, "provider_id": 1})
    docs = await cursor.to_list(length=None)
    return dict(Counter(d["provider_id"] for d in docs))


async def delete_provider_models(db: AsyncDatabase, user_id: str, provider_id: str) -> None:
    await db[COLLECTION].delete_many({"user_id": user_id, "provider_id": provider_id})
