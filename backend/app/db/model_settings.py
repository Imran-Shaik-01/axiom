"""A user's saved defaults (temperature, output limit) for each model.

Kept apart from the registry so refreshing a provider's model list never touches them.
Every function takes the owner's user_id (from the verified token) and filters by it.
"""

from datetime import UTC, datetime

from pymongo.asynchronous.database import AsyncDatabase

COLLECTION = "model_settings"


async def ensure_indexes(db: AsyncDatabase) -> None:
    await db[COLLECTION].create_index(
        [("user_id", 1), ("provider_id", 1), ("model_id", 1)], unique=True
    )


def _scope(user_id: str, provider_id: str, model_id: str) -> dict:
    return {"user_id": user_id, "provider_id": provider_id, "model_id": model_id}


async def get(db: AsyncDatabase, user_id: str, provider_id: str, model_id: str) -> dict | None:
    return await db[COLLECTION].find_one(_scope(user_id, provider_id, model_id), {"_id": 0})


async def save(
    db: AsyncDatabase,
    user_id: str,
    provider_id: str,
    model_id: str,
    temperature: float | None,
    max_output_tokens: int | None,
) -> None:
    now = datetime.now(UTC)
    await db[COLLECTION].update_one(
        _scope(user_id, provider_id, model_id),
        {
            "$set": {
                "temperature": temperature,
                "max_output_tokens": max_output_tokens,
                "updated_at": now,
            },
            "$setOnInsert": {"created_at": now},
        },
        upsert=True,
    )


async def delete(db: AsyncDatabase, user_id: str, provider_id: str, model_id: str) -> None:
    await db[COLLECTION].delete_one(_scope(user_id, provider_id, model_id))


async def list_for_user(
    db: AsyncDatabase, user_id: str, provider_id: str | None = None
) -> dict[tuple[str, str], dict]:
    query = {"user_id": user_id}
    if provider_id is not None:
        query["provider_id"] = provider_id
    docs = await db[COLLECTION].find(query, {"_id": 0}).to_list(length=None)
    return {(d["provider_id"], d["model_id"]): d for d in docs}


async def delete_provider_settings(db: AsyncDatabase, user_id: str, provider_id: str) -> None:
    await db[COLLECTION].delete_many({"user_id": user_id, "provider_id": provider_id})
