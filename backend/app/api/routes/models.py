from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.routes.providers import Claims, Db, load_saved_key, provider_or_404
from app.core.exceptions import AppError, NotFoundError
from app.db import api_keys as api_keys_repo
from app.db import model_settings as settings_repo
from app.db import models as models_repo
from app.schemas.common import ApiResponse
from app.schemas.models import (
    ModelEntry,
    ModelSettings,
    ModelSettingsRequest,
    ModelTestRequest,
    ModelTestResult,
)
from app.services.llm import ChatMessage, GenerationSettings, generate
from app.services.provider_check import CheckStatus

router = APIRouter(prefix="/models", tags=["Models"])

TEST_PROMPT = "Reply with one short sentence confirming that you are working."
TEST_COOLDOWN_SECONDS = 3  # stops double-clicks from spending tokens twice
ANTHROPIC_MAX_TEMPERATURE = 1.0


def to_entry(doc: dict, saved: dict | None = None) -> ModelEntry:
    return ModelEntry(
        provider_id=doc["provider_id"],
        model_id=doc["model_id"],
        name=doc["name"],
        context_window=doc.get("context_window"),
        max_output_tokens=doc.get("max_output_tokens"),
        refreshed_at=doc.get("refreshed_at"),
        test_status=doc.get("test_status"),
        tested_at=doc.get("tested_at"),
        test_latency_ms=doc.get("test_latency_ms"),
        settings=ModelSettings(
            temperature=(saved or {}).get("temperature"),
            max_output_tokens=(saved or {}).get("max_output_tokens"),
        ),
    )


async def model_in_registry_or_404(
    db, user_id: str, provider_id: str, model_id: str
) -> dict:
    """Only models in the user's own registry can be tested or configured."""
    await provider_or_404(db, provider_id)
    doc = await models_repo.get_model(db, user_id, provider_id, model_id)
    if doc is None:
        raise NotFoundError(
            "That model isn't in your model list. Refresh the provider's models first."
        )
    return doc


def validate_settings(
    provider_id: str, temperature: float | None, max_output_tokens: int | None, model_doc: dict
) -> None:
    if temperature is not None and provider_id == "anthropic" and temperature > ANTHROPIC_MAX_TEMPERATURE:
        raise AppError(
            "Anthropic models accept a temperature of up to 1.0.",
            status_code=422,
            code="invalid_settings",
        )
    limit = model_doc.get("max_output_tokens")
    if max_output_tokens is not None and limit is not None and max_output_tokens > limit:
        raise AppError(
            f"This model's output limit is {limit} tokens.",
            status_code=422,
            code="invalid_settings",
        )


@router.get("", response_model=ApiResponse[list[ModelEntry]])
async def list_my_models(
    claims: Claims,
    db: Db,
    provider: Annotated[str | None, Query(description="Only models of this provider")] = None,
):
    """The chat models available to the signed-in user, with test results and saved settings."""
    user_id = claims["sub"]
    if provider is not None:
        await provider_or_404(db, provider)
    docs = await models_repo.list_for_user(db, user_id, provider)
    saved = await settings_repo.list_for_user(db, user_id, provider)
    return ApiResponse[list[ModelEntry]](
        data=[to_entry(d, saved.get((d["provider_id"], d["model_id"]))) for d in docs]
    )


@router.put("/settings", response_model=ApiResponse[ModelEntry])
async def save_model_settings(payload: ModelSettingsRequest, claims: Claims, db: Db):
    """Saves default temperature and output limit for a model. Sending none clears them."""
    user_id = claims["sub"]
    model_doc = await model_in_registry_or_404(db, user_id, payload.provider_id, payload.model_id)
    validate_settings(payload.provider_id, payload.temperature, payload.max_output_tokens, model_doc)

    if payload.temperature is None and payload.max_output_tokens is None:
        await settings_repo.delete(db, user_id, payload.provider_id, payload.model_id)
    else:
        await settings_repo.save(
            db, user_id, payload.provider_id, payload.model_id,
            payload.temperature, payload.max_output_tokens,
        )

    saved = await settings_repo.get(db, user_id, payload.provider_id, payload.model_id)
    return ApiResponse[ModelEntry](data=to_entry(model_doc, saved))


@router.post("/test", response_model=ApiResponse[ModelTestResult])
async def test_model(payload: ModelTestRequest, claims: Claims, db: Db):
    """Sends one short prompt to a model with the user's saved key and records the outcome.

    The call spends a few tokens. Failures are reported in the body (`ok: false`) with a
    standard status, like the key test. The key is decrypted on the server only.
    """
    user_id = claims["sub"]
    provider_id, model_id = payload.provider_id, payload.model_id

    model_doc = await model_in_registry_or_404(db, user_id, provider_id, model_id)
    validate_settings(provider_id, payload.temperature, payload.max_output_tokens, model_doc)

    last = model_doc.get("tested_at")
    if last is not None:
        if last.tzinfo is None:
            last = last.replace(tzinfo=UTC)
        if (datetime.now(UTC) - last).total_seconds() < TEST_COOLDOWN_SECONDS:
            raise AppError(
                "Please wait a few seconds before testing this model again.",
                status_code=429,
                code="model_test_cooldown",
            )

    _, key = await load_saved_key(db, user_id, provider_id)

    saved = await settings_repo.get(db, user_id, provider_id, model_id)
    temperature = payload.temperature if payload.temperature is not None else (saved or {}).get("temperature")
    max_tokens = (
        payload.max_output_tokens
        if payload.max_output_tokens is not None
        else (saved or {}).get("max_output_tokens")
    )

    result = await generate(
        provider_id,
        model_id,
        key,
        [ChatMessage("user", TEST_PROMPT)],
        GenerationSettings(temperature, max_tokens),
    )

    await models_repo.set_test_result(db, user_id, provider_id, model_id, result.status.value, result.latency_ms)
    if result.status is CheckStatus.INVALID:
        # The provider rejected the key itself, so the provider card should say so too.
        await api_keys_repo.record_check(db, user_id, provider_id, "invalid")

    fresh = await models_repo.get_model(db, user_id, provider_id, model_id)
    return ApiResponse[ModelTestResult](
        data=ModelTestResult(
            ok=result.ok,
            status=result.status.value,
            message=result.message,
            reply=result.text,
            latency_ms=result.latency_ms,
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            model=to_entry(fresh or model_doc, saved),
        )
    )
