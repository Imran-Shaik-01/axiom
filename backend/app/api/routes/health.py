from datetime import UTC, datetime

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.core.config import get_settings
from app.db.mongo import check_connection
from app.schemas.common import ApiResponse

router = APIRouter(tags=["System"])


class HealthData(BaseModel):
    status: str
    service: str
    version: str
    environment: str
    database: str  # connected | unreachable | not_configured
    timestamp: datetime


@router.get("/health", response_model=ApiResponse[HealthData])
async def health(request: Request):
    settings = get_settings()
    return ApiResponse[HealthData](
        data=HealthData(
            status="ok",
            service=settings.app_name,
            version=settings.app_version,
            environment=settings.environment,
            database=await check_connection(request.app),
            timestamp=datetime.now(UTC),
        )
    )
