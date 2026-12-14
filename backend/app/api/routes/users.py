from typing import Annotated

from fastapi import APIRouter, Depends
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_claims, get_current_user
from app.db import users as users_repo
from app.db.mongo import get_db
from app.schemas.common import ApiResponse
from app.schemas.users import UpdateProfileRequest, User

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=ApiResponse[User])
async def read_me(user: Annotated[User, Depends(get_current_user)]):
    return ApiResponse[User](data=user)


@router.patch("/me", response_model=ApiResponse[User])
async def update_me(
    payload: UpdateProfileRequest,
    claims: Annotated[dict, Depends(get_claims)],
    db: Annotated[AsyncDatabase, Depends(get_db)],
):
    """Updates the signed-in user's profile (currently just the display name)."""
    doc = await users_repo.update_display_name(db, claims, payload.display_name)
    return ApiResponse[User](data=User.from_doc(doc))
