from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.providers import Provider


class ModelSettings(BaseModel):
    """The user's saved defaults for a model. None means "use the provider's default"."""

    temperature: float | None = None
    max_output_tokens: int | None = None


class ModelEntry(BaseModel):
    provider_id: str
    model_id: str
    name: str
    context_window: int | None = None
    max_output_tokens: int | None = None  # the model's own limit, when the provider reports it
    refreshed_at: datetime | None = None
    # Result of the last "test this model" call. None until the model has been tested.
    test_status: str | None = None
    tested_at: datetime | None = None
    test_latency_ms: int | None = None
    settings: ModelSettings = ModelSettings()


class RefreshResult(BaseModel):
    count: int
    provider: Provider


class ModelSettingsRequest(BaseModel):
    provider_id: str = Field(min_length=1, max_length=50)
    model_id: str = Field(min_length=1, max_length=200)
    temperature: float | None = Field(default=None, ge=0, le=2)
    max_output_tokens: int | None = Field(default=None, ge=1, le=65536)


class ModelTestRequest(ModelSettingsRequest):
    """Same fields as the settings. Omitted values fall back to the saved settings."""


class ModelTestResult(BaseModel):
    ok: bool
    status: str  # valid | invalid | forbidden | rate_limited | provider_error | network_error | model_not_found | bad_request | unexpected
    message: str
    reply: str | None = None
    latency_ms: int | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    model: ModelEntry
