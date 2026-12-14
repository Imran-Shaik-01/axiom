import base64

import pytest
from pydantic import SecretStr

from app.core.config import get_settings
from app.core.crypto import (
    DecryptionError,
    decrypt_secret,
    encrypt_secret,
    generate_key,
    mask_secret,
)
from app.core.exceptions import AppError

USER = "user-1"
PROVIDER = "groq"


@pytest.fixture(autouse=True)
def master_key(monkeypatch):
    monkeypatch.setattr(get_settings(), "encryption_key", SecretStr(generate_key()))


@pytest.mark.parametrize("secret", ["gsk_abc123XYZ", "key-with-unicode-ñ-✓", "x" * 500])
def test_roundtrip(secret):
    token = encrypt_secret(secret, user_id=USER, provider_id=PROVIDER)
    assert decrypt_secret(token, user_id=USER, provider_id=PROVIDER) == secret


def test_same_secret_encrypts_differently_each_time():
    a = encrypt_secret("gsk_abc123XYZ", user_id=USER, provider_id=PROVIDER)
    b = encrypt_secret("gsk_abc123XYZ", user_id=USER, provider_id=PROVIDER)
    assert a != b


def test_ciphertext_does_not_contain_the_secret():
    secret = "gsk_abc123XYZ-very-recognisable"
    token = encrypt_secret(secret, user_id=USER, provider_id=PROVIDER)
    assert secret not in token
    assert token.startswith("v1.")


def test_wrong_user_cannot_decrypt():
    token = encrypt_secret("gsk_abc123XYZ", user_id=USER, provider_id=PROVIDER)
    with pytest.raises(DecryptionError):
        decrypt_secret(token, user_id="someone-else", provider_id=PROVIDER)


def test_wrong_provider_cannot_decrypt():
    token = encrypt_secret("gsk_abc123XYZ", user_id=USER, provider_id=PROVIDER)
    with pytest.raises(DecryptionError):
        decrypt_secret(token, user_id=USER, provider_id="openai")


def test_tampered_ciphertext_is_rejected():
    token = encrypt_secret("gsk_abc123XYZ", user_id=USER, provider_id=PROVIDER)
    blob = bytearray(base64.urlsafe_b64decode(token.split(".", 1)[1]))
    blob[-1] ^= 0x01
    tampered = "v1." + base64.urlsafe_b64encode(bytes(blob)).decode()
    with pytest.raises(DecryptionError):
        decrypt_secret(tampered, user_id=USER, provider_id=PROVIDER)


def test_wrong_master_key_is_rejected(monkeypatch):
    token = encrypt_secret("gsk_abc123XYZ", user_id=USER, provider_id=PROVIDER)
    monkeypatch.setattr(get_settings(), "encryption_key", SecretStr(generate_key()))
    with pytest.raises(DecryptionError):
        decrypt_secret(token, user_id=USER, provider_id=PROVIDER)


@pytest.mark.parametrize("garbage", ["", "garbage", "v9.abc"])
def test_garbage_values_are_rejected(garbage):
    with pytest.raises(DecryptionError):
        decrypt_secret(garbage, user_id=USER, provider_id=PROVIDER)


def test_missing_master_key_is_a_clear_error(monkeypatch):
    monkeypatch.setattr(get_settings(), "encryption_key", SecretStr(""))
    with pytest.raises(AppError) as exc:
        encrypt_secret("gsk_abc123XYZ", user_id=USER, provider_id=PROVIDER)
    assert exc.value.status_code == 503
    assert exc.value.code == "encryption_not_configured"


def test_master_key_of_wrong_length_is_rejected(monkeypatch):
    short = base64.urlsafe_b64encode(b"only-16-bytes!!!").decode()
    monkeypatch.setattr(get_settings(), "encryption_key", SecretStr(short))
    with pytest.raises(AppError) as exc:
        encrypt_secret("gsk_abc123XYZ", user_id=USER, provider_id=PROVIDER)
    assert exc.value.code == "encryption_not_configured"


def test_mask_shows_only_the_last_four_characters():
    secret = "gsk_abcdefghijklmnop1234"
    masked = mask_secret(secret)
    assert masked.endswith("1234")
    assert secret[:-4] not in masked
    assert len(masked) < len(secret)


def test_mask_hides_short_keys_completely():
    assert mask_secret("short") == "••••"
    assert "short" not in mask_secret("short")


def test_generated_keys_are_32_bytes_and_unique():
    a, b = generate_key(), generate_key()
    assert a != b
    assert len(base64.urlsafe_b64decode(a)) == 32
