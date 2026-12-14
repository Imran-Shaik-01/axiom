from datetime import datetime
from typing import Literal

from pydantic import BaseModel, SecretStr

ConnectionStatus = Literal["connected", "invalid", "disconnected"]


class Provider(BaseModel):
    id: str
    name: str
    description: str
    models: list[str]
    key_url: str
    key_placeholder: str
    status: ConnectionStatus
    key_hint: str | None = None  # masked, e.g. "••••1234". The key itself is never returned.
    last_checked_at: datetime | None = None
    instructions: list[str] = []
    model_count: int = 0  # models in this user's registry for the provider


class ConnectKeyRequest(BaseModel):
    # SecretStr keeps the key out of logs, reprs and error output.
    api_key: SecretStr


class ConnectionTest(BaseModel):
    ok: bool
    check_status: str  # valid | invalid | forbidden | rate_limited | provider_error | network_error | unexpected
    message: str
    provider: Provider
