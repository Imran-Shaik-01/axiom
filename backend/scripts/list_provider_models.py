"""Manual check: lists the chat models a real API key can use. Nothing is stored and the
key is never printed (model names are not secret).

Usage (from the backend folder): python -m scripts.list_provider_models groq
"""

import asyncio
import getpass
import sys

from app.services.model_listing import LISTINGS, list_models


async def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in LISTINGS:
        print("Usage: python -m scripts.list_provider_models <provider>")
        print("Providers:", ", ".join(LISTINGS))
        return 1

    provider = sys.argv[1]
    key = getpass.getpass(f"{provider} API key (hidden): ")
    result = await list_models(provider, key)
    print(f"{result.status.value} - {result.message}")
    if not result.ok:
        return 2

    print(f"{len(result.models)} chat models found. First 25:")
    for model in result.models[:25]:
        extra = f"  (context {model.context_window:,})" if model.context_window else ""
        print(f"  {model.id}{extra}")
    return 0


sys.exit(asyncio.run(main()))
