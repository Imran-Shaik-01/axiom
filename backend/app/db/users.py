from datetime import UTC, datetime

from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

COLLECTION = "users"


async def ensure_indexes(db: AsyncDatabase) -> None:
    await db[COLLECTION].create_index("uid", unique=True)


async def upsert_from_claims(
    db: AsyncDatabase,
    claims: dict,
    *,
    touch_login: bool = False,
    display_name: str | None = None,
) -> dict:
    """Creates the user on first sign-in, otherwise refreshes basic account fields.

    display_name is only changed when the caller passes one explicitly (registration,
    profile edit), so later profile edits are never overwritten by sign-in syncs.
    """
    uid = claims["sub"]
    now = datetime.now(UTC)
    email = claims.get("email")
    photo = claims.get("picture")
    provider = (claims.get("firebase") or {}).get("sign_in_provider")

    set_fields: dict = {
        "email": email,
        "email_verified": bool(claims.get("email_verified", False)),
        "provider": provider,
        "updated_at": now,
    }
    if photo:
        set_fields["photo_url"] = photo
    if touch_login:
        set_fields["last_login_at"] = now
    if display_name:
        set_fields["display_name"] = display_name

    insert_fields: dict = {
        "uid": uid,
        "display_name": claims.get("name") or (email.split("@")[0] if email else "User"),
        "photo_url": None,
        "created_at": now,
        "last_login_at": now,
    }
    for key in set_fields:
        insert_fields.pop(key, None)  # MongoDB forbids the same field in both operators

    col = db[COLLECTION]
    try:
        return await col.find_one_and_update(
            {"uid": uid},
            {"$set": set_fields, "$setOnInsert": insert_fields},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
    except DuplicateKeyError:
        # Two first requests raced. The user exists now, so just read it.
        return await col.find_one({"uid": uid})


async def get_or_create(db: AsyncDatabase, claims: dict) -> dict:
    doc = await db[COLLECTION].find_one({"uid": claims["sub"]})
    if doc:
        return doc
    return await upsert_from_claims(db, claims)


async def update_display_name(db: AsyncDatabase, claims: dict, display_name: str) -> dict:
    """Changes the user's display name. Creates the user first if somehow missing."""
    doc = await db[COLLECTION].find_one_and_update(
        {"uid": claims["sub"]},
        {"$set": {"display_name": display_name, "updated_at": datetime.now(UTC)}},
        return_document=ReturnDocument.AFTER,
    )
    if doc is None:
        doc = await upsert_from_claims(db, claims, display_name=display_name)
    return doc
