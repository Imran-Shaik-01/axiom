import asyncio

import httpx
import pytest

from app.core.exceptions import NotFoundError
from app.services.model_listing import LISTINGS, MAX_MODELS, list_models
from app.services.provider_check import CHECKS, CheckStatus

KEY = "test-key-abcdef123456"

BODIES = {
    "groq": {
        "data": [
            {"id": "llama-3.3-70b-versatile", "active": True, "context_window": 131072, "max_completion_tokens": 32768},
            {"id": "whisper-large-v3", "active": True},
            {"id": "playai-tts", "active": True},
            {"id": "llama-guard-4-12b", "active": True},
            {"id": "retired-model", "active": False},
            {"id": "mixtral-8x7b", "active": True, "context_window": 32768},
        ]
    },
    "openai": {
        "data": [
            {"id": "gpt-5"},
            {"id": "gpt-5-mini"},
            {"id": "o3"},
            {"id": "text-embedding-3-large"},
            {"id": "whisper-1"},
            {"id": "dall-e-3"},
            {"id": "gpt-4o-audio-preview"},
            {"id": "gpt-3.5-turbo-instruct"},
            {"id": "gpt-image-1"},
            {"id": "davinci-002"},
        ]
    },
    "openrouter": {
        "data": [
            {
                "id": "openrouter/auto",
                "name": "Auto Router",
                "context_length": 2000000,
                "architecture": {"output_modalities": ["text"]},
                "top_provider": {"max_completion_tokens": 8192},
            },
            {"id": "image/maker", "name": "Image Maker", "architecture": {"output_modalities": ["image"]}},
            {"id": "vendor/plain", "name": "Plain Model"},
        ]
    },
    "anthropic": {
        "data": [
            {"id": "claude-sonnet-x", "display_name": "Claude Sonnet X", "max_input_tokens": 200000, "max_tokens": 64000},
            {"id": "claude-haiku-x", "display_name": "Claude Haiku X"},
        ],
        "has_more": False,
    },
    "gemini": {
        "models": [
            {
                "name": "models/gemini-2.5-pro",
                "displayName": "Gemini 2.5 Pro",
                "supportedGenerationMethods": ["generateContent", "countTokens"],
                "inputTokenLimit": 1048576,
                "outputTokenLimit": 65536,
            },
            {"name": "models/text-embedding-004", "supportedGenerationMethods": ["embedContent"]},
            {"name": "models/gemini-2.5-flash-preview-tts", "supportedGenerationMethods": ["generateContent"]},
            {"name": "models/gemini-live", "supportedGenerationMethods": ["bidiGenerateContent"]},
            {"name": "models/gemini-3-pro-image-preview", "supportedGenerationMethods": ["generateContent"]},
            {"name": "models/gemini-3.5-transcribe", "supportedGenerationMethods": ["generateContent"]},
            {"name": "models/gemini-2.5-computer-use-preview-10-2025", "supportedGenerationMethods": ["generateContent"]},
            {"name": "models/deep-research-preview-04-2026", "supportedGenerationMethods": ["generateContent"]},
        ]
    },
}

EXPECTED_IDS = {
    "groq": ["llama-3.3-70b-versatile", "mixtral-8x7b"],
    "openai": ["gpt-5", "gpt-5-mini", "o3"],
    "openrouter": ["openrouter/auto", "vendor/plain"],
    "anthropic": ["claude-haiku-x", "claude-sonnet-x"],
    "gemini": ["gemini-2.5-pro"],
}


def call(provider, key=KEY, *, status=200, body=None, error=None, text=None, headers=None):
    requests = []

    def handler(request):
        requests.append(request)
        if error is not None:
            raise error
        if text is not None:
            return httpx.Response(status, text=text, headers=headers)
        return httpx.Response(status, json=body if body is not None else {}, headers=headers)

    result = asyncio.run(list_models(provider, key, transport=httpx.MockTransport(handler)))
    return result, requests


@pytest.mark.parametrize("provider", list(BODIES))
def test_chat_models_are_extracted_and_non_chat_models_dropped(provider):
    result, _ = call(provider, body=BODIES[provider])
    assert result.ok
    assert [m.id for m in result.models] == EXPECTED_IDS[provider]


def test_metadata_is_kept_when_the_provider_supplies_it():
    groq, _ = call("groq", body=BODIES["groq"])
    llama = next(m for m in groq.models if m.id == "llama-3.3-70b-versatile")
    assert (llama.context_window, llama.max_output_tokens) == (131072, 32768)

    gemini, _ = call("gemini", body=BODIES["gemini"])
    pro = gemini.models[0]
    assert pro.id == "gemini-2.5-pro"  # the "models/" prefix is removed
    assert pro.name == "Gemini 2.5 Pro"
    assert (pro.context_window, pro.max_output_tokens) == (1048576, 65536)

    router, _ = call("openrouter", body=BODIES["openrouter"])
    auto = next(m for m in router.models if m.id == "openrouter/auto")
    assert auto.name == "Auto Router"
    assert auto.context_window == 2000000

    plain = next(m for m in router.models if m.id == "vendor/plain")
    assert plain.context_window is None


EXPECTED_REQUEST = {
    "groq": ("https://api.groq.com/openai/v1/models", "authorization", f"Bearer {KEY}"),
    "openai": ("https://api.openai.com/v1/models", "authorization", f"Bearer {KEY}"),
    "openrouter": ("https://openrouter.ai/api/v1/models", "authorization", f"Bearer {KEY}"),
    "anthropic": ("https://api.anthropic.com/v1/models", "x-api-key", KEY),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/models", "x-goog-api-key", KEY),
}


@pytest.mark.parametrize("provider", list(EXPECTED_REQUEST))
def test_request_uses_the_documented_endpoint_and_header(provider):
    url, header, value = EXPECTED_REQUEST[provider]
    _, requests = call(provider, body=BODIES[provider])

    assert len(requests) == 1
    assert str(requests[0].url).startswith(url)
    assert requests[0].headers[header] == value
    assert KEY not in str(requests[0].url)


def test_large_page_sizes_are_requested_where_providers_paginate():
    _, anthropic = call("anthropic", body=BODIES["anthropic"])
    _, gemini = call("gemini", body=BODIES["gemini"])
    assert anthropic[0].url.params["limit"] == "1000"
    assert gemini[0].url.params["pageSize"] == "1000"


def test_every_provider_has_a_listing_and_a_key_check():
    assert set(LISTINGS) == set(CHECKS) == set(BODIES)
    assert all(item.url.startswith("https://") for item in LISTINGS.values())


@pytest.mark.parametrize(
    "code,expected",
    [
        (401, CheckStatus.INVALID),
        (403, CheckStatus.FORBIDDEN),
        (429, CheckStatus.RATE_LIMITED),
        (500, CheckStatus.PROVIDER_ERROR),
        (404, CheckStatus.UNEXPECTED),
    ],
)
def test_failures_return_a_status_and_no_models(code, expected):
    result, _ = call("groq", status=code, body=BODIES["groq"])
    assert result.status is expected
    assert result.models == []
    assert not result.ok


@pytest.mark.parametrize("error", [httpx.ConnectTimeout("timed out"), httpx.ConnectError("refused")])
def test_network_problems_are_reported(error):
    result, _ = call("openai", error=error)
    assert result.status is CheckStatus.NETWORK_ERROR
    assert result.models == []


@pytest.mark.parametrize("text", ["not json at all", "[1, 2, 3]", "null"])
def test_unexpected_response_shapes_are_handled(text):
    result, _ = call("groq", text=text)
    assert result.status is CheckStatus.UNEXPECTED
    assert result.models == []


def test_odd_items_inside_a_valid_response_are_skipped():
    body = {"data": ["a string", 42, None, {"id": 7}, {"id": "llama-3.3-70b-versatile"}]}
    result, _ = call("groq", body=body)
    assert [m.id for m in result.models] == ["llama-3.3-70b-versatile"]


def test_duplicates_are_removed_and_results_are_sorted():
    body = {"data": [{"id": "gpt-5-mini"}, {"id": "gpt-5"}, {"id": "gpt-5"}]}
    result, _ = call("openai", body=body)
    assert [m.id for m in result.models] == ["gpt-5", "gpt-5-mini"]


def test_the_list_is_capped():
    body = {"data": [{"id": f"vendor/model-{i:04d}", "name": f"Model {i}"} for i in range(MAX_MODELS + 50)]}
    result, _ = call("openrouter", body=body)
    assert len(result.models) == MAX_MODELS


@pytest.mark.parametrize("bad_key", ["", "short", "has space inside1", "new\nline1234"])
def test_malformed_keys_never_reach_the_network(bad_key):
    result, requests = call("groq", key=bad_key, body=BODIES["groq"])
    assert result.status is CheckStatus.MALFORMED
    assert requests == []


def test_redirects_are_not_followed():
    result, requests = call("groq", status=302, headers={"location": "https://evil.example/steal"})
    assert result.status is CheckStatus.UNEXPECTED
    assert len(requests) == 1


def test_the_key_never_appears_in_any_message():
    for code in (200, 401, 403, 404, 429, 500):
        body = {"error": {"message": f"Incorrect API key provided: {KEY}"}}
        result, _ = call("openai", status=code, body=body)
        assert KEY not in result.message


def test_logs_never_contain_the_key(caplog):
    with caplog.at_level("INFO", logger="uvicorn.error"):
        call("groq", status=401, body={"error": {"message": f"bad key {KEY}"}})
        call("groq", body=BODIES["groq"])
    assert "Model listing for groq" in caplog.text
    assert KEY not in caplog.text


def test_unknown_provider_is_not_found():
    with pytest.raises(NotFoundError):
        asyncio.run(list_models("nope", KEY))
