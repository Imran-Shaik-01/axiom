"""Manual check: sends one short prompt to a model with a real API key.

Nothing is stored and the key is never printed. This spends a handful of tokens.

Usage (from the backend folder):
  python -m scripts.try_model groq <model-id>
  python -m scripts.try_model gemini <model-id> --temperature 0.2 --max-tokens 50
Tip: get model ids from `python -m scripts.list_provider_models <provider>`.
"""

import argparse
import asyncio
import getpass
import sys

from app.services.llm import BUILDERS, ChatMessage, GenerationSettings, generate

PROMPT = "Reply with one short sentence confirming that you are working."


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("provider", choices=list(BUILDERS))
    parser.add_argument("model")
    parser.add_argument("--temperature", type=float, default=None)
    parser.add_argument("--max-tokens", type=int, default=None)
    args = parser.parse_args()

    key = getpass.getpass(f"{args.provider} API key (hidden): ")
    settings = GenerationSettings(args.temperature, args.max_tokens)
    result = await generate(args.provider, args.model, key, [ChatMessage("user", PROMPT)], settings)

    print(f"{result.status.value} - {result.message}")
    if result.latency_ms is not None:
        print(f"latency: {result.latency_ms} ms")
    if result.ok:
        print(f"tokens: {result.input_tokens} in, {result.output_tokens} out")
        print("reply:", (result.text or "").strip()[:400])
        return 0
    return 2


sys.exit(asyncio.run(main()))
