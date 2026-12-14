"""Fetches the chat models a provider offers to a given API key.

Uses each provider's own model-list endpoint, so the registry never depends on model
names we typed from memory. The same safety rules as key checks apply: the key goes only
in a header, redirects are never followed, and nothing we return contains the key.

The "is this a chat model?" filters are heuristics, because most providers list embedding,
speech and image models next to chat models. A model that slips through is caught by the
per-model connection test.
"""

import logging
from collections.abc import Callable
from dataclasses import dataclass, field

import httpx

from app.core.exceptions import NotFoundError
from app.services.provider_check import (
    CHECKS,
    CheckStatus,
    classify_response,
    clean_key,
    ssl_context,
    status_result,
)

logger = logging.getLogger("uvicorn.error")

MAX_MODELS = 500


@dataclass(frozen=True)
class ModelInfo:
    id: str  # the provider's own model id, sent back to the provider when calling it
    name: str  # display name
    context_window: int | None = None
    max_output_tokens: int | None = None


@dataclass(frozen=True)
class ListResult:
    status: CheckStatus
    message: str
    models: list[ModelInfo] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.status is CheckStatus.VALID


def _int_or_none(value) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else None


def _text(value) -> str | None:
    return value if isinstance(value, str) and value.strip() else None


def _excluded(model_id: str, words: tuple[str, ...]) -> bool:
    lowered = model_id.lower()
    return any(w in lowered for w in words)


GROQ_NOT_CHAT = ("whisper", "tts", "guard", "orpheus", "playai", "embed")
OPENAI_NOT_CHAT = (
    "embedding", "whisper", "tts", "dall-e", "image", "audio", "realtime",
    "transcribe", "moderation", "instruct", "search-preview",
)
OPENAI_CHAT_PREFIXES = ("gpt-", "o1", "o3", "o4", "chatgpt-")
GEMINI_NOT_CHAT = (
    "tts", "embedding", "aqa", "imagen", "veo", "image", "transcribe", "computer-use", "deep-research", "nano-banana",
)


def _parse_groq(body: dict) -> list[ModelInfo]:
    models = []
    for m in body.get("data") or []:
        model_id = _text(m.get("id")) if isinstance(m, dict) else None
        if not model_id or m.get("active") is False or _excluded(model_id, GROQ_NOT_CHAT):
            continue
        models.append(
            ModelInfo(model_id, model_id, _int_or_none(m.get("context_window")), _int_or_none(m.get("max_completion_tokens")))
        )
    return models


def _parse_openai(body: dict) -> list[ModelInfo]:
    models = []
    for m in body.get("data") or []:
        model_id = _text(m.get("id")) if isinstance(m, dict) else None
        if not model_id or not model_id.startswith(OPENAI_CHAT_PREFIXES):
            continue
        if _excluded(model_id, OPENAI_NOT_CHAT):
            continue
        models.append(ModelInfo(model_id, model_id))
    return models


def _parse_openrouter(body: dict) -> list[ModelInfo]:
    models = []
    for m in body.get("data") or []:
        model_id = _text(m.get("id")) if isinstance(m, dict) else None
        if not model_id:
            continue
        architecture = m.get("architecture") if isinstance(m.get("architecture"), dict) else {}
        outputs = architecture.get("output_modalities")
        if isinstance(outputs, list) and "text" not in outputs:
            continue  # image or audio generators
        top = m.get("top_provider") if isinstance(m.get("top_provider"), dict) else {}
        models.append(
            ModelInfo(model_id, _text(m.get("name")) or model_id, _int_or_none(m.get("context_length")), _int_or_none(top.get("max_completion_tokens")))
        )
    return models


def _parse_anthropic(body: dict) -> list[ModelInfo]:
    models = []
    for m in body.get("data") or []:
        model_id = _text(m.get("id")) if isinstance(m, dict) else None
        if not model_id:
            continue
        models.append(
            ModelInfo(model_id, _text(m.get("display_name")) or model_id, _int_or_none(m.get("max_input_tokens")), _int_or_none(m.get("max_tokens")))
        )
    return models


def _parse_gemini(body: dict) -> list[ModelInfo]:
    models = []
    for m in body.get("models") or []:
        if not isinstance(m, dict):
            continue
        full_name = _text(m.get("name"))
        methods = m.get("supportedGenerationMethods")
        if not full_name or not isinstance(methods, list) or "generateContent" not in methods:
            continue
        model_id = full_name.removeprefix("models/")
        if _excluded(model_id, GEMINI_NOT_CHAT):
            continue
        models.append(
            ModelInfo(model_id, _text(m.get("displayName")) or model_id, _int_or_none(m.get("inputTokenLimit")), _int_or_none(m.get("outputTokenLimit")))
        )
    return models


@dataclass(frozen=True)
class Listing:
    url: str
    params: dict[str, str] | None
    parse: Callable[[dict], list[ModelInfo]]


LISTINGS: dict[str, Listing] = {
    "groq": Listing("https://api.groq.com/openai/v1/models", None, _parse_groq),
    "openai": Listing("https://api.openai.com/v1/models", None, _parse_openai),
    "openrouter": Listing("https://openrouter.ai/api/v1/models", None, _parse_openrouter),
    "anthropic": Listing("https://api.anthropic.com/v1/models", {"limit": "1000"}, _parse_anthropic),
    "gemini": Listing("https://generativelanguage.googleapis.com/v1beta/models", {"pageSize": "1000"}, _parse_gemini),
}


async def list_models(
    provider_id: str,
    api_key: str,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> ListResult:
    listing = LISTINGS.get(provider_id)
    if listing is None:
        raise NotFoundError(f"Provider '{provider_id}' was not found.")

    key = clean_key(api_key)
    if key is None:
        result = status_result(CheckStatus.MALFORMED, provider_id)
        return ListResult(result.status, result.message)

    spec = CHECKS[provider_id]  # same authentication headers as the key check
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(15.0, connect=5.0),
            follow_redirects=False,  # never forward the key to another address
            verify=ssl_context(),
            transport=transport,
            headers={"User-Agent": "Axiom/0.1"},
        ) as client:
            response = await client.get(listing.url, headers=spec.headers(key), params=listing.params)
    except httpx.HTTPError:
        status = CheckStatus.NETWORK_ERROR
    else:
        status = classify_response(spec, response)
        if status is CheckStatus.VALID:
            try:
                body = response.json()
                if not isinstance(body, dict):
                    raise ValueError("unexpected shape")
                parsed = listing.parse(body)
            except (ValueError, TypeError, AttributeError):
                status = CheckStatus.UNEXPECTED
            else:
                unique = {m.id: m for m in parsed}  # drop duplicates
                models = sorted(unique.values(), key=lambda m: m.id)[:MAX_MODELS]
                logger.info("Model listing for %s: %d models", provider_id, len(models))
                return ListResult(CheckStatus.VALID, "Models loaded.", models)

    logger.info("Model listing for %s: %s", provider_id, status.value)
    result = status_result(status, provider_id)
    return ListResult(result.status, result.message)
