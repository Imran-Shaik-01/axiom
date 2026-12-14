import asyncio
import ssl
from functools import lru_cache

import certifi
import jwt
from jwt import PyJWKClient, PyJWKClientConnectionError, PyJWTError

from app.core.config import get_settings
from app.core.exceptions import AppError

# Google's public keys for Firebase ID tokens
JWKS_URL = (
    "https://www.googleapis.com/service_accounts/v1/jwk/"
    "securetoken@system.gserviceaccount.com"
)


@lru_cache
def _jwk_client() -> PyJWKClient:
    # certifi's CA bundle avoids CERTIFICATE_VERIFY_FAILED with python.org Python on macOS
    context = ssl.create_default_context(cafile=certifi.where())
    return PyJWKClient(JWKS_URL, lifespan=3600, timeout=10, ssl_context=context)


def _signing_key(token: str):
    """Blocking call that returns Google's public key for this token."""
    return _jwk_client().get_signing_key_from_jwt(token).key


def _invalid() -> AppError:
    return AppError(
        "Your session is invalid or has expired. Please sign in again.",
        status_code=401,
        code="invalid_token",
    )


async def verify_firebase_token(token: str) -> dict:
    """Verifies a Firebase ID token and returns its claims.

    Checks the signature (RS256 only), expiry, audience (our project) and issuer.
    """
    project_id = get_settings().firebase_project_id
    if not project_id:
        raise AppError(
            "Authentication is not configured on the server.",
            status_code=503,
            code="auth_not_configured",
        )

    try:
        key = await asyncio.to_thread(_signing_key, token)
        claims = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            audience=project_id,
            issuer=f"https://securetoken.google.com/{project_id}",
            leeway=10,  # tolerate small clock differences
            options={"require": ["exp", "iat", "aud", "iss", "sub"]},
        )
    except PyJWKClientConnectionError as exc:
        raise AppError(
            "Could not verify your session right now. Please try again.",
            status_code=503,
            code="auth_unavailable",
        ) from exc
    except PyJWTError as exc:
        raise _invalid() from exc

    sub = claims.get("sub")
    if not isinstance(sub, str) or not sub or len(sub) > 128:
        raise _invalid()
    return claims
