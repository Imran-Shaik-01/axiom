"""One interface for calling chat models, whichever provider runs them.

LangChain chat classes do the provider-specific work (one adapter per provider, built in
`build_chat_model`). Everything above this module sees only `generate(...)`, which returns a
`GenerationResult`: either the reply text and usage, or a status from our standard set with a
fixed, safe message.

Safety rules: the API key is used only to build the chat model and is never logged or
returned; raw exception text (which can echo request details) is never returned or logged,
only a classified status; retries are disabled here (`max_retries=0`) so that fallback logic
can decide what to do next.
"""

import asyncio
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass

import httpx
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from pydantic import SecretStr

from app.core.exceptions import NotFoundError
from app.services.provider_check import CheckStatus, clean_key, status_result

logger = logging.getLogger("uvicorn.error")

# The Google adapter logs a WARNING containing the provider's full error text every time it
# retries. We never want provider error text in logs, so only real errors from it are shown.
logging.getLogger("langchain_google_genai").setLevel(logging.ERROR)

REQUEST_TIMEOUT_SECONDS = 30
# A hard limit on one whole call. Some adapters (Google's, for example) do not honour their
# own timeout setting, and a provider that hangs must fail fast so fallback can take over.
CALL_DEADLINE_SECONDS = 40
DEFAULT_ANTHROPIC_MAX_TOKENS = 1024  # Anthropic requires an output limit on every request
ANTHROPIC_MAX_TEMPERATURE = 1.0
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
MAX_REPLY_CHARS = 20_000


@dataclass(frozen=True)
class ChatMessage:
    role: str  # "system" | "user" | "assistant"
    content: str


@dataclass(frozen=True)
class GenerationSettings:
    temperature: float | None = None
    max_output_tokens: int | None = None


@dataclass(frozen=True)
class GenerationResult:
    status: CheckStatus
    message: str
    text: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    latency_ms: int | None = None

    @property
    def ok(self) -> bool:
        return self.status is CheckStatus.VALID


def _options(**values) -> dict:
    """Drops unset values: some adapters reject None for parameters that have defaults."""
    return {k: v for k, v in values.items() if v is not None}


def _build_groq(model_id: str, key: str, s: GenerationSettings) -> BaseChatModel:
    from langchain_groq import ChatGroq

    return ChatGroq(
        model=model_id,
        api_key=SecretStr(key),
        timeout=REQUEST_TIMEOUT_SECONDS,
        max_retries=0,
        **_options(temperature=s.temperature, max_tokens=s.max_output_tokens),
    )


def _build_openai(model_id: str, key: str, s: GenerationSettings) -> BaseChatModel:
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=model_id,
        api_key=SecretStr(key),
        timeout=REQUEST_TIMEOUT_SECONDS,
        max_retries=0,
        **_options(temperature=s.temperature, max_tokens=s.max_output_tokens),
    )


def _build_openrouter(model_id: str, key: str, s: GenerationSettings) -> BaseChatModel:
    from langchain_openai import ChatOpenAI

    # OpenRouter speaks the OpenAI protocol, so the same adapter works with another address.
    return ChatOpenAI(
        model=model_id,
        api_key=SecretStr(key),
        base_url=OPENROUTER_BASE_URL,
        default_headers={"X-Title": "Axiom"},
        timeout=REQUEST_TIMEOUT_SECONDS,
        max_retries=0,
        **_options(temperature=s.temperature, max_tokens=s.max_output_tokens),
    )


def _build_anthropic(model_id: str, key: str, s: GenerationSettings) -> BaseChatModel:
    from langchain_anthropic import ChatAnthropic

    temperature = None if s.temperature is None else min(s.temperature, ANTHROPIC_MAX_TEMPERATURE)
    return ChatAnthropic(
        model=model_id,
        api_key=SecretStr(key),
        timeout=REQUEST_TIMEOUT_SECONDS,
        max_retries=0,
        max_tokens=s.max_output_tokens or DEFAULT_ANTHROPIC_MAX_TOKENS,
        **_options(temperature=temperature),
    )


def _build_gemini(model_id: str, key: str, s: GenerationSettings) -> BaseChatModel:
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(
        model=model_id,
        google_api_key=SecretStr(key),
        timeout=REQUEST_TIMEOUT_SECONDS,
        max_retries=0,
        **_options(temperature=s.temperature, max_output_tokens=s.max_output_tokens),
    )


BUILDERS: dict[str, Callable[[str, str, GenerationSettings], BaseChatModel]] = {
    "groq": _build_groq,
    "openai": _build_openai,
    "openrouter": _build_openrouter,
    "anthropic": _build_anthropic,
    "gemini": _build_gemini,
}


def build_chat_model(
    provider_id: str, model_id: str, api_key: str, settings: GenerationSettings | None = None
) -> BaseChatModel:
    builder = BUILDERS.get(provider_id)
    if builder is None:
        raise NotFoundError(f"Provider '{provider_id}' was not found.")
    return builder(model_id, api_key, settings or GenerationSettings())


def _chain(exc: BaseException, depth: int = 6):
    seen = []
    current: BaseException | None = exc
    while current is not None and len(seen) < depth and current not in seen:
        seen.append(current)
        current = current.__cause__ or current.__context__
    return seen


def _http_status(exc: BaseException) -> int | None:
    for attr in ("status_code", "code", "http_status"):
        value = getattr(exc, attr, None)
        if isinstance(value, int) and not isinstance(value, bool) and 100 <= value <= 599:
            return value
    return None


def classify_exception(exc: BaseException) -> CheckStatus:
    """Maps any error raised while calling a model to one of our standard statuses.

    Looks through the whole chain of causes, because LangChain adapters wrap the provider
    SDK's error. The exception text is only inspected here, never returned or logged.
    """
    for err in _chain(exc):
        code = _http_status(err)
        if code is not None:
            if code == 400:
                text = str(err).lower()
                if "api_key_invalid" in text or "api key not valid" in text:
                    return CheckStatus.INVALID  # Gemini reports a bad key as HTTP 400
                return CheckStatus.BAD_REQUEST
            if code == 401:
                return CheckStatus.INVALID
            if code in (402, 403):
                return CheckStatus.FORBIDDEN
            if code == 404:
                return CheckStatus.MODEL_NOT_FOUND
            if code in (408, 504):
                return CheckStatus.TIMEOUT
            if code == 429:
                return CheckStatus.RATE_LIMITED
            if code in (413, 422):
                return CheckStatus.BAD_REQUEST
            if code >= 500:
                return CheckStatus.PROVIDER_ERROR
            return CheckStatus.UNEXPECTED
        if isinstance(err, (httpx.TimeoutException, TimeoutError)):
            return CheckStatus.TIMEOUT
        if isinstance(err, (httpx.TransportError, ConnectionError)):
            return CheckStatus.NETWORK_ERROR
        name = type(err).__name__.lower()
        if "timeout" in name:
            return CheckStatus.TIMEOUT
        if "connection" in name:
            return CheckStatus.NETWORK_ERROR
    return CheckStatus.UNEXPECTED


def _text_of(content) -> str:
    """Replies are usually a string, but some models return a list of content blocks."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type", "text") == "text":
                text = block.get("text")
                if isinstance(text, str):
                    parts.append(text)
        return "".join(parts)
    return ""


def _to_langchain(messages: list[ChatMessage]) -> list[BaseMessage]:
    kinds = {"system": SystemMessage, "user": HumanMessage, "assistant": AIMessage}
    out: list[BaseMessage] = []
    for m in messages:
        kind = kinds.get(m.role)
        if kind is None:
            raise ValueError(f"Unknown message role: {m.role!r}")
        out.append(kind(content=m.content))
    return out


def _fail(status: CheckStatus, provider_id: str, latency_ms: int | None = None) -> GenerationResult:
    result = status_result(status, provider_id)
    return GenerationResult(result.status, result.message, latency_ms=latency_ms)


async def generate(
    provider_id: str,
    model_id: str,
    api_key: str,
    messages: list[ChatMessage],
    settings: GenerationSettings | None = None,
    *,
    chat_model: BaseChatModel | None = None,
) -> GenerationResult:
    """Sends the messages to the model and returns its reply, or a classified failure.

    `chat_model` lets tests (and later the fallback engine) supply a prebuilt model.
    """
    if provider_id not in BUILDERS:
        raise NotFoundError(f"Provider '{provider_id}' was not found.")

    key = clean_key(api_key)
    if key is None:
        return _fail(CheckStatus.MALFORMED, provider_id)

    try:
        model = chat_model or build_chat_model(provider_id, model_id, key, settings)
        lc_messages = _to_langchain(messages)
    except Exception as exc:  # a construction problem, not a provider answer
        logger.warning("Could not set up %s model call (%s)", provider_id, type(exc).__name__)
        return _fail(CheckStatus.UNEXPECTED, provider_id)

    started = time.perf_counter()
    try:
        reply = await asyncio.wait_for(model.ainvoke(lc_messages), timeout=CALL_DEADLINE_SECONDS)
    except Exception as exc:
        latency = int((time.perf_counter() - started) * 1000)
        status = classify_exception(exc)
        # Provider, model and outcome only. Never the exception text or the key.
        logger.info("Model call %s/%s failed: %s (%s)", provider_id, model_id, status.value, type(exc).__name__)
        return _fail(status, provider_id, latency)

    latency = int((time.perf_counter() - started) * 1000)
    usage = getattr(reply, "usage_metadata", None) or {}
    text = _text_of(reply.content)[:MAX_REPLY_CHARS]
    logger.info("Model call %s/%s succeeded in %d ms", provider_id, model_id, latency)
    return GenerationResult(
        CheckStatus.VALID,
        "Model call successful.",
        text=text,
        input_tokens=usage.get("input_tokens"),
        output_tokens=usage.get("output_tokens"),
        latency_ms=latency,
    )
