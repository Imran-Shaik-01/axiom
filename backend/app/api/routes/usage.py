from typing import Annotated

from fastapi import APIRouter, Query

from app.data import mock
from app.schemas.common import ApiResponse
from app.schemas.usage import UsageData

router = APIRouter(prefix="/usage", tags=["Usage"])


@router.get("", response_model=ApiResponse[UsageData])
def get_usage(days: Annotated[int, Query(ge=1, le=90, description="Number of days (1-90)")] = 7):
    breakdown = [
        {**health, **mock.PROVIDER_TOTALS[health["name"]]}
        for health in mock.PROVIDER_HEALTH
    ]
    return ApiResponse[UsageData](
        data=UsageData(
            days=days,
            providers=[{"key": k, "name": n} for k, n in mock.PROVIDER_KEYS],
            points=mock.generate_usage(days),
            breakdown=breakdown,
        )
    )
