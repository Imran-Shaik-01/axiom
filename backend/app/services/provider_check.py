"""Provider-specific API key checks.

Each check makes ONE cheap authenticated request that does not spend tokens. The key is
only ever sent in a header (never in a URL), redirects are never followed, and the
messages we return never contain the key or the provider's raw response.
"""

import logging
import ssl
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from functools import lru_cache

import certifi
import httpx

from app.core.exceptions import NotFoundError
from app.data.providers import PROVIDERS

logger = logging.getLogger("uvicorn.error")

NAMES = {p["id"]: p["name"] for p in PROVIDERS}

MIN_KEY_LENGTH = 8
MAX_KEY_LENGTH = 512


class CheckStatus(StrEnum):
    VALID = "valid"
    MALFORMED = "malformed"  # not sent to the provider at all
    INVALID = "invalid"  # the provider rejected the key
    FORBIDDEN = "forbidden"  # key recognised, but not allowed (restrictions, region, permissions)
    RATE_LIMITED = "rate_limited"
    PROVIDER_ERROR = "provider_error"  # provider outage (5xx)
    NETWORK_ERROR = "network_error"  # timeout or connection problem
    UNEXPECTED = "unexpected"
    MODEL_NOT_FOUND = "model_not_found"  # the model is not available to this key
    BAD_REQUEST = "bad_request"  # the provider rejected the request settings
    TIMEOUT = "timeout"  # the provider took too long to answer


@dataclass(frozen=True)
class CheckResult:
    status: CheckStatus
    message: str

    @property
    def ok(self) -> bool:
        return self.status is CheckStatus.VALID


MESSAGES = {
    CheckStatus.VALID: "Connection successful.",
    CheckStatus.MALFORMED: "That doesn't look like a valid API key. Check for extra spaces or characters.",
    CheckStatus.INVALID: "{name} rejected this API key. Check that it was copied correctly and hasn't been revoked or expired.",
    CheckStatus.FORBIDDEN: "{name} recognised the key but isn't allowing this request. Check the key's permissions, restrictions, region and billing.",
    CheckStatus.RATE_LIMITED: "{name} is rate limiting requests right now. Wait a minute and try again.",
    CheckStatus.PROVIDER_ERROR: "{name} is having problems right now. Please try again shortly.",
    CheckStatus.NETWORK_ERROR: "Couldn't reach {name}. Check your connection and try again.",
    CheckStatus.UNEXPECTED: "{name} returned an unexpected response. Please try again.",
    CheckStatus.MODEL_NOT_FOUND: "{name} doesn't offer that model to this key. Refresh the model list and choose another model.",
    CheckStatus.BAD_REQUEST: "{name} rejected the request settings. Try a lower output limit or a different temperature.",
    CheckStatus.TIMEOUT: "{name} took too long to respond. Try again, or choose a faster model.",
}


def _result(status: CheckStatus, provider_id: str) -> CheckResult:
    return CheckResult(status, MESSAGES[status].format(name=NAMES.get(provider_id, "The provider")))


def _bearer(key: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {key}"}


def _anthropic_headers(key: str) -> dict[str, str]:
    return {"x-api-key": key, "anthropic-version": "2023-06-01"}


def _gemini_headers(key: str) -> dict[str, str]:
    return {"x-goog-api-key": key}


def _gemini_key_rejected(response: httpx.Response) -> bool:
    """Gemini reports a bad key as HTTP 400 with reason API_KEY_INVALID."""
    text = response.text.lower()
    return "api_key_invalid" in text or "api key not valid" in text


@dataclass(frozen=True)
class ProviderCheck:
    url: str
    headers: Callable[[str], dict[str, str]]
    params: dict[str, str] | None = None
    bad_request_means_invalid: Callable[[httpx.Response], bool] | None = None


CHECKS: dict[str, ProviderCheck] = {
    "groq": ProviderCheck("https://api.groq.com/openai/v1/models", _bearer),
    "openai": ProviderCheck("https://api.openai.com/v1/models", _bearer),
    # OpenRouter's /models accepts any key. /key is the endpoint that actually checks it.
    "openrouter": ProviderCheck("https://openrouter.ai/api/v1/key", _bearer),
    "anthropic": ProviderCheck("https://api.anthropic.com/v1/models", _anthropic_headers),
    "gemini": ProviderCheck(
        "https://generativelanguage.googleapis.com/v1beta/models",
        _gemini_headers,
        params={"pageSize": "1"},
        bad_request_means_invalid=_gemini_key_rejected,
    ),
}


def clean_key(raw: str) -> str | None:
    """Trims pasted whitespace and rejects anything that is not a plausible API key."""
    key = raw.strip()
    if not MIN_KEY_LENGTH <= len(key) <= MAX_KEY_LENGTH:
        return None
    if not key.isascii() or not key.isprintable() or any(c.isspace() for c in key):
        return None
    return key


@lru_cache
def _ssl_context() -> ssl.SSLContext:
    # certifi's CA bundle avoids CERTIFICATE_VERIFY_FAILED with python.org Python on macOS.
    return ssl.create_default_context(cafile=certifi.where())


def _classify(spec: ProviderCheck, response: httpx.Response) -> CheckStatus:
    code = response.status_code
    if 200 <= code < 300:
        return CheckStatus.VALID
    if code == 401:
        return CheckStatus.INVALID
    if code == 403:
        return CheckStatus.FORBIDDEN
    if code == 429:
        return CheckStatus.RATE_LIMITED
    if code == 400 and spec.bad_request_means_invalid and spec.bad_request_means_invalid(response):
        return CheckStatus.INVALID
    if code >= 500:  # includes 529 "overloaded"
        return CheckStatus.PROVIDER_ERROR
    return CheckStatus.UNEXPECTED


async def check_key(
    provider_id: str,
    api_key: str,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> CheckResult:
    spec = CHECKS.get(provider_id)
    if spec is None:
        raise NotFoundError(f"Provider '{provider_id}' was not found.")

    key = clean_key(api_key)
    if key is None:
        return _result(CheckStatus.MALFORMED, provider_id)

    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(10.0, connect=5.0),
            follow_redirects=False,  # never forward the key to another address
            verify=_ssl_context(),
            transport=transport,
            headers={"User-Agent": "Axiom/0.1"},
        ) as client:
            response = await client.get(spec.url, headers=spec.headers(key), params=spec.params)
    except httpx.HTTPError:
        status = CheckStatus.NETWORK_ERROR
    else:
        status = _classify(spec, response)

    # Log the provider and outcome only, never the key.
    logger.info("Key check for %s: %s", provider_id, status.value)
    return _result(status, provider_id)


# Shared with other services that talk to providers (model listing).
ssl_context = _ssl_context
classify_response = _classify
status_result = _result
