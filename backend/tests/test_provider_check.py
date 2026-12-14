import asyncio

import httpx
import pytest

from app.core.exceptions import NotFoundError
from app.data.providers import PROVIDERS
from app.services.provider_check import CHECKS, CheckStatus, check_key

KEY = "test-key-abcdef123456"

EXPECTED = {
    "groq": ("https://api.groq.com/openai/v1/models", "authorization", f"Bearer {KEY}"),
    "openai": ("https://api.openai.com/v1/models", "authorization", f"Bearer {KEY}"),
    "openrouter": ("https://openrouter.ai/api/v1/key", "authorization", f"Bearer {KEY}"),
    "anthropic": ("https://api.anthropic.com/v1/models", "x-api-key", KEY),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/models", "x-goog-api-key", KEY),
}


def call(provider, key=KEY, *, status=200, body=None, error=None, headers=None):
    """Runs a check against a fake network. Returns (result, requests that were sent)."""
    requests = []

    def handler(request):
        requests.append(request)
        if error is not None:
            raise error
        return httpx.Response(status, json=body if body is not None else {}, headers=headers)

    result = asyncio.run(check_key(provider, key, transport=httpx.MockTransport(handler)))
    return result, requests


@pytest.mark.parametrize("provider", list(EXPECTED))
def test_key_goes_in_the_documented_header_and_never_in_the_url(provider):
    url, header, value = EXPECTED[provider]
    result, requests = call(provider)

    assert result.status is CheckStatus.VALID
    assert len(requests) == 1
    assert str(requests[0].url).startswith(url)
    assert requests[0].headers[header] == value
    assert KEY not in str(requests[0].url)
    if provider == "anthropic":
        assert requests[0].headers["anthropic-version"]


def test_all_endpoints_use_https():
    assert all(spec.url.startswith("https://") for spec in CHECKS.values())


def test_every_seeded_provider_has_a_check():
    assert set(CHECKS) == {p["id"] for p in PROVIDERS}


@pytest.mark.parametrize(
    "code,expected",
    [
        (200, CheckStatus.VALID),
        (204, CheckStatus.VALID),
        (401, CheckStatus.INVALID),
        (403, CheckStatus.FORBIDDEN),
        (429, CheckStatus.RATE_LIMITED),
        (500, CheckStatus.PROVIDER_ERROR),
        (529, CheckStatus.PROVIDER_ERROR),
        (404, CheckStatus.UNEXPECTED),
        (402, CheckStatus.UNEXPECTED),
    ],
)
def test_status_codes_are_classified(code, expected):
    result, _ = call("groq", status=code)
    assert result.status is expected


GEMINI_BAD_KEY = {
    "error": {
        "code": 400,
        "message": "API key not valid. Please pass a valid API key.",
        "status": "INVALID_ARGUMENT",
        "details": [{"reason": "API_KEY_INVALID"}],
    }
}


@pytest.mark.parametrize(
    "provider,body,expected",
    [
        ("gemini", GEMINI_BAD_KEY, CheckStatus.INVALID),
        ("gemini", {"error": {"message": "Bad request"}}, CheckStatus.UNEXPECTED),
        ("groq", GEMINI_BAD_KEY, CheckStatus.UNEXPECTED),
    ],
)
def test_http_400_only_means_a_bad_key_for_gemini(provider, body, expected):
    result, _ = call(provider, status=400, body=body)
    assert result.status is expected


def test_redirects_are_not_followed():
    result, requests = call("groq", status=302, headers={"location": "https://evil.example/steal"})
    assert result.status is CheckStatus.UNEXPECTED
    assert len(requests) == 1


@pytest.mark.parametrize("error", [httpx.ConnectTimeout("timed out"), httpx.ConnectError("refused")])
def test_network_problems_are_reported_clearly(error):
    result, _ = call("openai", error=error)
    assert result.status is CheckStatus.NETWORK_ERROR


@pytest.mark.parametrize(
    "bad_key",
    ["", "short", "has space inside1", "new\nline1234", "ünïcode-key-1234", "x" * 600],
)
def test_malformed_keys_never_reach_the_network(bad_key):
    result, requests = call("groq", key=bad_key)
    assert result.status is CheckStatus.MALFORMED
    assert requests == []


def test_pasted_whitespace_is_trimmed():
    result, requests = call("groq", key=f"  {KEY}\n")
    assert result.status is CheckStatus.VALID
    assert requests[0].headers["authorization"] == f"Bearer {KEY}"


def test_the_key_never_appears_in_any_message():
    for code in (200, 400, 401, 402, 403, 404, 429, 500):
        # Some providers echo the key back in error bodies. We must not repeat it.
        body = {"error": {"message": f"Incorrect API key provided: {KEY}"}}
        result, _ = call("openai", status=code, body=body)
        assert KEY not in result.message


def test_unknown_provider_is_not_found():
    with pytest.raises(NotFoundError):
        asyncio.run(check_key("nope", KEY))


def test_logs_never_contain_the_key(caplog):
    with caplog.at_level("INFO", logger="uvicorn.error"):
        # A provider that echoes the key back in its error body must not leak it into logs.
        call("groq", status=401, body={"error": {"message": f"bad key {KEY}"}})
        call("gemini")
    assert "groq" in caplog.text  # logging did happen
    assert KEY not in caplog.text
