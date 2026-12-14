"""Keeps a user's model registry in step with what their provider key can use."""

from pymongo.asynchronous.database import AsyncDatabase

from app.db import models as models_repo
from app.services.model_listing import ListResult, list_models


async def refresh_models(
    db: AsyncDatabase, user_id: str, provider_id: str, api_key: str
) -> ListResult:
    """Fetches the provider's model list and, if that worked, replaces the stored list.

    A failed fetch leaves the existing registry untouched.
    """
    result = await list_models(provider_id, api_key)
    if result.ok:
        await models_repo.replace_provider_models(db, user_id, provider_id, result.models)
    return result
