"""Manual check of a real API key. Nothing is stored and the key is never printed.

Usage (from the backend folder): python -m scripts.check_provider_key groq
"""

import asyncio
import getpass
import sys

from app.services.provider_check import CHECKS, check_key


async def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in CHECKS:
        print("Usage: python -m scripts.check_provider_key <provider>")
        print("Providers:", ", ".join(CHECKS))
        return 1

    provider = sys.argv[1]
    key = getpass.getpass(f"{provider} API key (hidden): ")
    result = await check_key(provider, key)
    print(f"{result.status.value} - {result.message}")
    return 0 if result.ok else 2


sys.exit(asyncio.run(main()))
