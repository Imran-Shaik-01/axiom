from pymongo.asynchronous.database import AsyncDatabase

from app.data.providers import PROVIDERS

COLLECTION = "providers"


async def ensure_indexes(db: AsyncDatabase) -> None:
    await db[COLLECTION].create_index("id", unique=True)


async def seed(db: AsyncDatabase) -> None:
    """Creates or refreshes the provider documents. Safe to run on every startup.

    Directory info and order come from code. The `enabled` flag is only set when a
    provider is first created, so disabling one in the database sticks.
    """
    col = db[COLLECTION]
    for order, provider in enumerate(PROVIDERS):
        await col.update_one(
            {"id": provider["id"]},
            {
                "$set": {**provider, "order": order},
                "$setOnInsert": {"enabled": True},
            },
            upsert=True,
        )


async def list_providers(db: AsyncDatabase) -> list[dict]:
    cursor = db[COLLECTION].find({"enabled": True}, {"_id": 0}).sort("order", 1)
    return await cursor.to_list(length=None)


async def get_provider(db: AsyncDatabase, provider_id: str) -> dict | None:
    return await db[COLLECTION].find_one({"id": provider_id, "enabled": True}, {"_id": 0})
