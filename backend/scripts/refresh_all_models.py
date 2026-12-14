"""Dev tool: rebuilds the model registry from every saved API key.

Run it once after adding the registry, so keys connected before it existed get their models.
It runs on your machine with your .env, decrypts keys in memory only, and prints counts and
provider names only (never keys or user ids).

Usage (from the backend folder): python -m scripts.refresh_all_models
"""

import asyncio

import certifi
from pymongo import AsyncMongoClient

from app.core.config import get_settings
from app.core.crypto import DecryptionError, decrypt_secret
from app.db import models as models_repo
from app.services.model_listing import list_models


async def main() -> None:
    settings = get_settings()
    client = AsyncMongoClient(
        settings.mongodb_uri.get_secret_value(),
        serverSelectionTimeoutMS=10000,
        tlsCAFile=certifi.where(),
        tz_aware=True,
    )
    try:
        db = client[settings.mongodb_db]
        await models_repo.ensure_indexes(db)

        found = 0
        async for doc in db["api_keys"].find({}):
            found += 1
            user_id, provider_id = doc["user_id"], doc["provider_id"]
            try:
                key = decrypt_secret(doc["encrypted_key"], user_id=user_id, provider_id=provider_id)
            except DecryptionError:
                print(f"{provider_id}: saved key could not be read, skipped")
                continue

            result = await list_models(provider_id, key)
            if result.ok:
                await models_repo.replace_provider_models(db, user_id, provider_id, result.models)
                print(f"{provider_id}: {len(result.models)} models stored")
            else:
                print(f"{provider_id}: {result.status.value} - {result.message}")

        if found == 0:
            print("No saved API keys found.")
    finally:
        await client.close()


asyncio.run(main())
