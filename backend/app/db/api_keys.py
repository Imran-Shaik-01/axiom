"""Users' provider API keys, stored encrypted.

Every function takes the owner's user_id and filters by it. Callers must pass the ID
from the verified token, never an ID supplied by the client.
"""

from datetime import UTC, datetime

from pymongo.asynchronous.database import AsyncDatabase

COLLECTION = "api_keys"


async def ensure_indexes(db: AsyncDatabase) -> None:
    await db[COLLECTION].create_index([("user_id", 1), ("provider_id", 1)], unique=True)


async def save_key(
    db: AsyncDatabase,
    *,
    user_id: str,
    provider_id: str,
    encrypted_key: str,
    key_hint: str,
    check_status: str,
) -> None:
    now = datetime.now(UTC)
    await db[COLLECTION].update_one(
        {"user_id": user_id, "provider_id": provider_id},
        {
            "$set": {
                "encrypted_key": encrypted_key,
                "key_hint": key_hint,
                "status": "connected",
                "last_check_status": check_status,
                "last_checked_at": now,
                "updated_at": now,
            },
            "$setOnInsert": {"created_at": now},
        },
        upsert=True,
    )


async def get_key(db: AsyncDatabase, user_id: str, provider_id: str) -> dict | None:
    """Returns the full document INCLUDING the encrypted key. Server-side use only."""
    return await db[COLLECTION].find_one(
        {"user_id": user_id, "provider_id": provider_id}, {"_id": 0}
    )


async def list_keys(db: AsyncDatabase, user_id: str) -> list[dict]:
    """The user's key records WITHOUT the encrypted values."""
    cursor = db[COLLECTION].find({"user_id": user_id}, {"_id": 0, "encrypted_key": 0})
    return await cursor.to_list(length=None)


async def delete_key(db: AsyncDatabase, user_id: str, provider_id: str) -> bool:
    result = await db[COLLECTION].delete_one({"user_id": user_id, "provider_id": provider_id})
    return result.deleted_count > 0


async def record_check(
    db: AsyncDatabase, user_id: str, provider_id: str, check_status: str
) -> None:
    """Stores the outcome of a re-test.

    A confirmed-valid key is "connected" and a rejected key is "invalid". Temporary
    problems (rate limits, network, provider outages) leave the status unchanged.
    """
    now = datetime.now(UTC)
    fields = {"last_check_status": check_status, "last_checked_at": now, "updated_at": now}
    if check_status == "valid":
        fields["status"] = "connected"
    elif check_status == "invalid":
        fields["status"] = "invalid"
    await db[COLLECTION].update_one(
        {"user_id": user_id, "provider_id": provider_id}, {"$set": fields}
    )
