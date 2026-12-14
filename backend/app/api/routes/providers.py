import logging
from typing import Annotated

from fastapi import APIRouter, Depends
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import PyMongoError

from app.api.deps import get_claims
from app.core.crypto import DecryptionError, decrypt_secret, encrypt_secret, mask_secret
from app.core.exceptions import AppError, NotFoundError
from app.db import api_keys as api_keys_repo
from app.db import model_settings as settings_repo
from app.db import models as models_repo
from app.db import providers as providers_repo
from app.db.mongo import get_db
from app.schemas.common import ApiResponse
from app.schemas.models import RefreshResult
from app.schemas.providers import ConnectionTest, ConnectKeyRequest, Provider
from app.services.model_listing import ListResult
from app.services.model_registry import refresh_models
from app.services.provider_check import MESSAGES, CheckResult, CheckStatus, check_key, clean_key

logger = logging.getLogger("uvicorn.error")

router = APIRouter(prefix="/providers", tags=["Providers"])

Claims = Annotated[dict, Depends(get_claims)]
Db = Annotated[AsyncDatabase, Depends(get_db)]

# How a failed provider check is reported to the client: (HTTP status, error code)
CHECK_ERRORS = {
    CheckStatus.MALFORMED: (422, "invalid_api_key"),
    CheckStatus.INVALID: (422, "invalid_api_key"),
    CheckStatus.FORBIDDEN: (422, "api_key_forbidden"),
    CheckStatus.RATE_LIMITED: (429, "provider_rate_limited"),
    CheckStatus.PROVIDER_ERROR: (502, "provider_unavailable"),
    CheckStatus.UNEXPECTED: (502, "provider_unavailable"),
    CheckStatus.NETWORK_ERROR: (502, "provider_unreachable"),
    CheckStatus.TIMEOUT: (504, "provider_timeout"),
    CheckStatus.MODEL_NOT_FOUND: (404, "model_unavailable"),
    CheckStatus.BAD_REQUEST: (422, "invalid_request"),
}


def to_provider(doc: dict, key_doc: dict | None = None, model_count: int = 0) -> Provider:
    """Builds the API model for one user. Only safe fields are ever copied from key_doc."""
    data = {
        **doc,
        "status": "disconnected",
        "key_hint": None,
        "last_checked_at": None,
        "model_count": model_count,
    }
    if key_doc:
        data["status"] = key_doc.get("status", "connected")
        data["key_hint"] = key_doc.get("key_hint")
        data["last_checked_at"] = key_doc.get("last_checked_at")
    return Provider.model_validate(data)


def check_error(result: CheckResult | ListResult) -> AppError:
    status_code, code = CHECK_ERRORS[result.status]
    return AppError(result.message, status_code=status_code, code=code)


async def provider_or_404(db: AsyncDatabase, provider_id: str) -> dict:
    doc = await providers_repo.get_provider(db, provider_id)
    if doc is None:
        raise NotFoundError(f"Provider '{provider_id}' was not found.")
    return doc


async def load_saved_key(db: AsyncDatabase, user_id: str, provider_id: str) -> tuple[dict, str]:
    """Returns (key record, decrypted key). The key must never leave the server."""
    key_doc = await api_keys_repo.get_key(db, user_id, provider_id)
    if key_doc is None:
        raise NotFoundError("No API key is saved for this provider.")
    try:
        key = decrypt_secret(key_doc["encrypted_key"], user_id=user_id, provider_id=provider_id)
    except DecryptionError:
        raise AppError(
            "The saved key can't be read. Please enter it again.",
            status_code=409,
            code="key_unreadable",
        ) from None
    return key_doc, key


@router.get("", response_model=ApiResponse[list[Provider]])
async def list_providers(claims: Claims, db: Db):
    user_id = claims["sub"]
    docs = await providers_repo.list_providers(db)
    keys = {k["provider_id"]: k for k in await api_keys_repo.list_keys(db, user_id)}
    counts = await models_repo.counts_by_provider(db, user_id)
    return ApiResponse[list[Provider]](
        data=[to_provider(d, keys.get(d["id"]), counts.get(d["id"], 0)) for d in docs]
    )


@router.get("/{provider_id}", response_model=ApiResponse[Provider])
async def get_provider(provider_id: str, claims: Claims, db: Db):
    doc = await provider_or_404(db, provider_id)
    user_id = claims["sub"]
    key_doc = await api_keys_repo.get_key(db, user_id, provider_id)
    counts = await models_repo.counts_by_provider(db, user_id)
    return ApiResponse[Provider](data=to_provider(doc, key_doc, counts.get(provider_id, 0)))


@router.put("/{provider_id}/key", response_model=ApiResponse[Provider])
async def connect_key(provider_id: str, payload: ConnectKeyRequest, claims: Claims, db: Db):
    """Tests the key with the provider and, only if it works, stores it encrypted.

    Afterwards it also loads the provider's model list into the user's registry. That part
    is best effort: if it fails the key is still saved and models can be refreshed later.
    """
    doc = await provider_or_404(db, provider_id)
    user_id = claims["sub"]

    key = clean_key(payload.api_key.get_secret_value())
    if key is None:
        status_code, code = CHECK_ERRORS[CheckStatus.MALFORMED]
        raise AppError(MESSAGES[CheckStatus.MALFORMED], status_code=status_code, code=code)

    result = await check_key(provider_id, key)
    if not result.ok:
        raise check_error(result)

    await api_keys_repo.save_key(
        db,
        user_id=user_id,
        provider_id=provider_id,
        encrypted_key=encrypt_secret(key, user_id=user_id, provider_id=provider_id),
        key_hint=mask_secret(key),
        check_status=result.status.value,
    )

    try:
        await refresh_models(db, user_id, provider_id, key)
    except PyMongoError:
        logger.warning("Could not store the model list for %s after connecting", provider_id)

    saved = await api_keys_repo.get_key(db, user_id, provider_id)
    counts = await models_repo.counts_by_provider(db, user_id)
    return ApiResponse[Provider](data=to_provider(doc, saved, counts.get(provider_id, 0)))


@router.delete("/{provider_id}/key", response_model=ApiResponse[Provider])
async def delete_key(provider_id: str, claims: Claims, db: Db):
    doc = await provider_or_404(db, provider_id)
    user_id = claims["sub"]
    if not await api_keys_repo.delete_key(db, user_id, provider_id):
        raise NotFoundError("No API key is saved for this provider.")
    await models_repo.delete_provider_models(db, user_id, provider_id)
    await settings_repo.delete_provider_settings(db, user_id, provider_id)
    return ApiResponse[Provider](data=to_provider(doc))


@router.post("/{provider_id}/key/test", response_model=ApiResponse[ConnectionTest])
async def test_saved_key(provider_id: str, claims: Claims, db: Db):
    """Re-tests the saved key. The key is decrypted on the server and never returned."""
    doc = await provider_or_404(db, provider_id)
    user_id = claims["sub"]
    _, key = await load_saved_key(db, user_id, provider_id)

    result = await check_key(provider_id, key)
    await api_keys_repo.record_check(db, user_id, provider_id, result.status.value)
    fresh = await api_keys_repo.get_key(db, user_id, provider_id)
    counts = await models_repo.counts_by_provider(db, user_id)
    return ApiResponse[ConnectionTest](
        data=ConnectionTest(
            ok=result.ok,
            check_status=result.status.value,
            message=result.message,
            provider=to_provider(doc, fresh, counts.get(provider_id, 0)),
        )
    )


@router.post("/{provider_id}/models/refresh", response_model=ApiResponse[RefreshResult])
async def refresh_provider_models(provider_id: str, claims: Claims, db: Db):
    """Re-fetches the model list from the provider using the user's saved key."""
    doc = await provider_or_404(db, provider_id)
    user_id = claims["sub"]
    key_doc, key = await load_saved_key(db, user_id, provider_id)

    result = await refresh_models(db, user_id, provider_id, key)
    if not result.ok:
        raise check_error(result)

    counts = await models_repo.counts_by_provider(db, user_id)
    return ApiResponse[RefreshResult](
        data=RefreshResult(
            count=len(result.models),
            provider=to_provider(doc, key_doc, counts.get(provider_id, 0)),
        )
    )
