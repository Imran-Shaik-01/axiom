from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, StringConstraints


class User(BaseModel):
    id: str  # Firebase UID
    email: str | None = None
    display_name: str | None = None
    photo_url: str | None = None
    provider: str | None = None  # password | google.com
    email_verified: bool = False
    created_at: datetime
    last_login_at: datetime | None = None

    @classmethod
    def from_doc(cls, doc: dict) -> "User":
        return cls(
            id=doc["uid"],
            email=doc.get("email"),
            display_name=doc.get("display_name"),
            photo_url=doc.get("photo_url"),
            provider=doc.get("provider"),
            email_verified=bool(doc.get("email_verified", False)),
            created_at=doc["created_at"],
            last_login_at=doc.get("last_login_at"),
        )


DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class SyncRequest(BaseModel):
    """Optional body for POST /auth/sync (sent at registration)."""

    display_name: DisplayName | None = None


class UpdateProfileRequest(BaseModel):
    """Body for PATCH /users/me."""

    display_name: DisplayName
