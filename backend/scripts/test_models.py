"""Dev tool: tests the listed models of one provider with your saved key and records the results.

Providers list some models your account cannot actually use (Google, for example, still lists
models it has retired for new users). This sends one short prompt to each model and stores the
outcome in the registry, so the model picker can show what really works.

It runs on your machine with your .env, decrypts keys in memory only, and prints model ids,
statuses and timings only (never keys or user ids). Every test spends a handful of tokens, so
by default only the first 10 models are tested. Use --match and --limit to choose.

Usage (from the backend folder):
  python -m scripts.test_models gemini
  python -m scripts.test_models gemini --match flash --limit 20
"""

import argparse
import asyncio
from collections import Counter

import certifi
from pymongo import AsyncMongoClient

from app.core.config import get_settings
from app.core.crypto import DecryptionError, decrypt_secret
from app.db import models as models_repo
from app.services.llm import BUILDERS, ChatMessage, GenerationSettings, generate

PROMPT = "Reply with one short sentence confirming that you are working."
PAUSE_SECONDS = 1.0


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("provider", choices=list(BUILDERS))
    parser.add_argument("--limit", type=int, default=10, help="most models to test (default 10)")
    parser.add_argument("--match", default=None, help="only models whose id contains this text")
    args = parser.parse_args()

    settings = get_settings()
    client = AsyncMongoClient(
        settings.mongodb_uri.get_secret_value(),
        serverSelectionTimeoutMS=10000,
        tlsCAFile=certifi.where(),
        tz_aware=True,
    )
    try:
        db = client[settings.mongodb_db]
        accounts = 0
        async for key_doc in db["api_keys"].find({"provider_id": args.provider}):
            accounts += 1
            user_id = key_doc["user_id"]
            try:
                key = decrypt_secret(key_doc["encrypted_key"], user_id=user_id, provider_id=args.provider)
            except DecryptionError:
                print(f"account {accounts}: saved key could not be read, skipped")
                continue

            models = await models_repo.list_for_user(db, user_id, args.provider)
            if args.match:
                models = [m for m in models if args.match in m["model_id"]]
            models = models[: args.limit]
            print(f"account {accounts}: testing {len(models)} {args.provider} models")

            tally: Counter[str] = Counter()
            for m in models:
                result = await generate(
                    args.provider, m["model_id"], key, [ChatMessage("user", PROMPT)], GenerationSettings()
                )
                await models_repo.set_test_result(
                    db, user_id, args.provider, m["model_id"], result.status.value, result.latency_ms
                )
                tally[result.status.value] += 1
                ms = f"{result.latency_ms} ms" if result.latency_ms is not None else "-"
                print(f"  {result.status.value:15s} {ms:>9s}  {m['model_id']}")
                await asyncio.sleep(PAUSE_SECONDS)

            print("  summary:", ", ".join(f"{k}: {v}" for k, v in sorted(tally.items())) or "nothing tested")

        if accounts == 0:
            print(f"No saved {args.provider} key found.")
    finally:
        await client.close()


asyncio.run(main())
