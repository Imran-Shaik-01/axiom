from typing import Annotated

from fastapi import APIRouter, Depends
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_claims
from app.db import users as users_repo
from app.db.mongo import get_db
from app.schemas.common import ApiResponse
from app.schemas.users import SyncRequest, User

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/sync", response_model=ApiResponse[User])
async def sync_user(
    claims: Annotated[dict, Depends(get_claims)],
    db: Annotated[AsyncDatabase, Depends(get_db)],
    payload: SyncRequest | None = None,
):
    """Called by the frontend right after sign-in. Creates or refreshes the user record."""
    doc = await users_repo.upsert_from_claims(
        db,
        claims,
        touch_login=True,
        display_name=payload.display_name if payload else None,
    )
    return ApiResponse[User](data=User.from_doc(doc))
