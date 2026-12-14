from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import AppError
from app.core.security import verify_firebase_token
from app.db import users as users_repo
from app.db.mongo import get_db
from app.schemas.users import User

bearer_scheme = HTTPBearer(auto_error=False)


async def get_claims(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> dict:
    """Verifies the `Authorization: Bearer <token>` header and returns its claims."""
    if creds is None or not creds.credentials:
        raise AppError("Authentication required.", status_code=401, code="unauthorized")
    return await verify_firebase_token(creds.credentials)


async def get_current_user(
    claims: Annotated[dict, Depends(get_claims)],
    db: Annotated[AsyncDatabase, Depends(get_db)],
) -> User:
    """Use on any endpoint that must only be reachable by a signed-in user."""
    doc = await users_repo.get_or_create(db, claims)
    return User.from_doc(doc)
