"""Encryption for secrets we must store and later use (users' provider API keys).

AES-256-GCM with a random nonce per value. The owner and provider are mixed in as
associated data, so a stored value only decrypts for the same user and provider it
was encrypted for, and any tampering is detected.

Stored format: "v1." + base64url(nonce + ciphertext + tag)
"""

import base64
import binascii
import os
import secrets

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings
from app.core.exceptions import AppError

VERSION = "v1"
NONCE_BYTES = 12
TAG_BYTES = 16


class DecryptionError(Exception):
    """The stored value could not be decrypted (tampered, wrong owner, wrong key, or invalid)."""


def generate_key() -> str:
    """A new random master key, base64 encoded."""
    return base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()


def _master_key() -> bytes:
    raw = get_settings().encryption_key.get_secret_value()
    key = b""
    if raw:
        try:
            key = base64.urlsafe_b64decode(raw.encode())
        except (binascii.Error, ValueError):
            key = b""
    if len(key) != 32:
        raise AppError(
            "Secure storage is not configured on the server.",
            status_code=503,
            code="encryption_not_configured",
        )
    return key


def _aad(user_id: str, provider_id: str) -> bytes:
    return f"axiom:{user_id}:{provider_id}".encode()


def encrypt_secret(plaintext: str, *, user_id: str, provider_id: str) -> str:
    key = _master_key()
    nonce = os.urandom(NONCE_BYTES)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext.encode(), _aad(user_id, provider_id))
    return f"{VERSION}." + base64.urlsafe_b64encode(nonce + ciphertext).decode()


def decrypt_secret(token: str, *, user_id: str, provider_id: str) -> str:
    key = _master_key()
    try:
        version, _, payload = token.partition(".")
        if version != VERSION or not payload:
            raise DecryptionError("Unsupported format.")
        blob = base64.urlsafe_b64decode(payload.encode())
        if len(blob) < NONCE_BYTES + TAG_BYTES:
            raise DecryptionError("Value is too short.")
        nonce, ciphertext = blob[:NONCE_BYTES], blob[NONCE_BYTES:]
        return AESGCM(key).decrypt(nonce, ciphertext, _aad(user_id, provider_id)).decode()
    except (InvalidTag, binascii.Error, ValueError, UnicodeDecodeError):
        raise DecryptionError("Could not decrypt the stored value.") from None


def mask_secret(plaintext: str) -> str:
    """A safe hint for display. Shows at most the last 4 characters, never short keys."""
    if len(plaintext) <= 8:
        return "••••"
    return "••••" + plaintext[-4:]
