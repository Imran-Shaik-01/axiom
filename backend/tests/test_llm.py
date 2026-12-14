import asyncio
import logging

import httpx
import pytest
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.core.exceptions import NotFoundError
from app.services import llm
from app.services.llm import (
    BUILDERS,
    MAX_REPLY_CHARS,
    ChatMessage,
    GenerationSettings,
    build_chat_model,
    classify_exception,
    generate,
)
from app.services.provider_check import CheckStatus

KEY = "test-key-abcdef123456"
HELLO = [ChatMessage("user", "hi")]


class Stub:
    """Stands in for a LangChain chat model: only `ainvoke` is used."""

    def __init__(self, reply=None, error=None):
        self.reply = reply
        self.error = error
        self.calls = []

    async def ainvoke(self, messages):
        self.calls.append(messages)
        if self.error is not None:
            raise self.error
        return self.reply


def run(model, *, provider="groq", key=KEY, messages=HELLO, settings=None):
    return asyncio.run(generate(provider, "some-model", key, messages, settings, chat_model=model))


class HttpError(Exception):
    def __init__(self, code, text="boom"):
        super().__init__(text)
        self.status_code = code


class GoogleStyleError(Exception):
    """Google's client libraries put the HTTP status in `.code`."""

    def __init__(self, code, text="boom"):
        super().__init__(text)
        self.code = code


# ---- building chat models ------------------------------------------------------------


@pytest.mark.parametrize("provider", list(BUILDERS))
def test_every_provider_builds_with_no_settings(provider):
    assert build_chat_model(provider, "some-model", KEY) is not None


@pytest.mark.parametrize("provider,limit_attr", [("groq", "max_tokens"), ("openai", "max_tokens"), ("openrouter", "max_tokens"), ("anthropic", "max_tokens"), ("gemini", "max_output_tokens")])
def test_settings_timeout_and_no_retries_reach_the_adapter(provider, limit_attr):
    model = build_chat_model(provider, "some-model", KEY, GenerationSettings(temperature=0.3, max_output_tokens=77))
    assert model.temperature == 0.3
    assert getattr(model, limit_attr) == 77
    assert model.max_retries == 0  # retries are decided by our own fallback logic


def test_openrouter_uses_the_openai_adapter_with_openrouters_address():
    model = build_chat_model("openrouter", "vendor/some-model", KEY)
    assert model.openai_api_base == llm.OPENROUTER_BASE_URL


def test_anthropic_gets_a_default_output_limit_and_a_capped_temperature():
    assert build_chat_model("anthropic", "m", KEY).max_tokens == llm.DEFAULT_ANTHROPIC_MAX_TOKENS
    assert build_chat_model("anthropic", "m", KEY, GenerationSettings(temperature=1.8)).temperature == 1.0


def test_unknown_provider_is_not_found():
    with pytest.raises(NotFoundError):
        build_chat_model("nope", "m", KEY)
    with pytest.raises(NotFoundError):
        asyncio.run(generate("nope", "m", KEY, HELLO))


# ---- successful calls ------------------------------------------------------------------


def test_a_reply_returns_text_usage_and_latency():
    reply = AIMessage(content="hello there", usage_metadata={"input_tokens": 4, "output_tokens": 2, "total_tokens": 6})
    result = run(Stub(reply))

    assert result.ok
    assert result.text == "hello there"
    assert (result.input_tokens, result.output_tokens) == (4, 2)
    assert result.latency_ms is not None


def test_replies_made_of_content_blocks_are_flattened_to_text():
    reply = AIMessage(content=[{"type": "text", "text": "a"}, {"type": "thinking", "thinking": "secret thoughts"}, {"type": "text", "text": "b"}, "c"])
    result = run(Stub(reply))
    assert result.text == "abc"


def test_missing_usage_information_is_fine():
    result = run(Stub(AIMessage(content="hi")))
    assert result.ok
    assert result.input_tokens is None and result.output_tokens is None


def test_very_long_replies_are_truncated():
    result = run(Stub(AIMessage(content="x" * (MAX_REPLY_CHARS + 500))))
    assert len(result.text) == MAX_REPLY_CHARS


def test_messages_are_converted_in_order_with_the_right_types():
    stub = Stub(AIMessage(content="ok"))
    run(stub, messages=[ChatMessage("system", "be brief"), ChatMessage("user", "hi"), ChatMessage("assistant", "yo")])

    sent = stub.calls[0]
    assert [type(m) for m in sent] == [SystemMessage, HumanMessage, AIMessage]
    assert [m.content for m in sent] == ["be brief", "hi", "yo"]


def test_an_unknown_message_role_is_a_setup_error_not_a_crash():
    stub = Stub(AIMessage(content="ok"))
    result = run(stub, messages=[ChatMessage("robot", "hi")])
    assert result.status is CheckStatus.UNEXPECTED
    assert stub.calls == []


def test_the_adapter_is_built_with_the_cleaned_key_and_the_settings(monkeypatch):
    captured = {}

    def fake_build(provider_id, model_id, api_key, settings=None):
        captured.update(provider=provider_id, model=model_id, key=api_key, settings=settings)
        return Stub(AIMessage(content="ok"))

    monkeypatch.setattr(llm, "build_chat_model", fake_build)
    settings = GenerationSettings(temperature=0.5, max_output_tokens=10)
    result = asyncio.run(generate("groq", "m1", f"  {KEY}\n", HELLO, settings))

    assert result.ok
    assert captured == {"provider": "groq", "model": "m1", "key": KEY, "settings": settings}


def test_a_failure_while_building_the_adapter_is_reported_not_raised(monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError(f"cannot build with {KEY}")

    monkeypatch.setitem(BUILDERS, "groq", broken)
    result = asyncio.run(generate("groq", "m", KEY, HELLO))
    assert result.status is CheckStatus.UNEXPECTED
    assert KEY not in result.message


@pytest.mark.parametrize("bad_key", ["", "short", "has space inside1", "new\nline1234"])
def test_malformed_keys_never_reach_a_model(bad_key):
    stub = Stub(AIMessage(content="ok"))
    result = run(stub, key=bad_key)
    assert result.status is CheckStatus.MALFORMED
    assert stub.calls == []


# ---- classifying failures ----------------------------------------------------------------


@pytest.mark.parametrize(
    "code,expected",
    [
        (400, CheckStatus.BAD_REQUEST),
        (401, CheckStatus.INVALID),
        (402, CheckStatus.FORBIDDEN),
        (403, CheckStatus.FORBIDDEN),
        (404, CheckStatus.MODEL_NOT_FOUND),
        (408, CheckStatus.TIMEOUT),
        (413, CheckStatus.BAD_REQUEST),
        (418, CheckStatus.UNEXPECTED),
        (422, CheckStatus.BAD_REQUEST),
        (429, CheckStatus.RATE_LIMITED),
        (500, CheckStatus.PROVIDER_ERROR),
        (503, CheckStatus.PROVIDER_ERROR),
        (504, CheckStatus.TIMEOUT),
        (529, CheckStatus.PROVIDER_ERROR),
    ],
)
def test_http_errors_map_to_standard_statuses(code, expected):
    assert classify_exception(HttpError(code)) is expected
    assert classify_exception(GoogleStyleError(code)) is expected


def test_gemini_reports_a_bad_key_as_http_400():
    assert classify_exception(GoogleStyleError(400, "API key not valid. Please pass a valid API key.")) is CheckStatus.INVALID
    assert classify_exception(HttpError(400, "reason: API_KEY_INVALID")) is CheckStatus.INVALID


def test_errors_wrapped_by_the_adapter_are_unwrapped():
    try:
        try:
            raise HttpError(429)
        except HttpError as inner:
            raise RuntimeError("adapter wrapper") from inner
    except RuntimeError as wrapped:
        assert classify_exception(wrapped) is CheckStatus.RATE_LIMITED


@pytest.mark.parametrize("error", [httpx.ConnectTimeout("t"), httpx.ReadTimeout("r"), TimeoutError()])
def test_timeouts_map_to_timeout(error):
    assert classify_exception(error) is CheckStatus.TIMEOUT


@pytest.mark.parametrize("error", [httpx.ConnectError("c"), ConnectionError()])
def test_connection_problems_map_to_network_error(error):
    assert classify_exception(error) is CheckStatus.NETWORK_ERROR


class HangingStub:
    """A model that never answers, to prove the hard deadline works."""

    def __init__(self):
        self.cancelled = False

    async def ainvoke(self, messages):
        try:
            await asyncio.sleep(30)
        except asyncio.CancelledError:
            self.cancelled = True
            raise


def test_a_call_that_hangs_is_cut_off_at_the_deadline(monkeypatch):
    monkeypatch.setattr(llm, "CALL_DEADLINE_SECONDS", 0.05)
    stub = HangingStub()
    result = run(stub)

    assert result.status is CheckStatus.TIMEOUT
    assert stub.cancelled
    assert result.latency_ms is not None and result.latency_ms < 5000
    assert "took too long" in result.message


def test_unknown_errors_map_to_unexpected():
    assert classify_exception(ValueError("odd")) is CheckStatus.UNEXPECTED


def test_a_failed_call_returns_a_safe_message_and_the_latency():
    leaky = HttpError(401, f"Incorrect API key provided: {KEY} (secret-detail)")
    result = run(Stub(error=leaky))

    assert result.status is CheckStatus.INVALID
    assert not result.ok
    assert result.text is None
    assert result.latency_ms is not None
    assert KEY not in result.message
    assert "secret-detail" not in result.message


def test_logs_never_contain_the_key_or_the_providers_error_text(caplog):
    leaky = HttpError(401, f"Incorrect API key provided: {KEY} (secret-detail)")
    with caplog.at_level("INFO", logger="uvicorn.error"):
        run(Stub(error=leaky))
        run(Stub(AIMessage(content="fine")))
    assert "Model call groq/some-model" in caplog.text
    assert KEY not in caplog.text
    assert "secret-detail" not in caplog.text


def test_the_google_adapters_retry_warnings_are_not_logged(caplog):
    with caplog.at_level("WARNING"):
        logging.getLogger("langchain_google_genai.chat_models").warning(
            "Retrying _achat_with_retry as it raised NotFound: 404 leak-detail"
        )
    assert "leak-detail" not in caplog.text
