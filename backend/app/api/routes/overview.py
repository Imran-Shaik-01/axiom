from fastapi import APIRouter

from app.data import mock
from app.schemas.common import ApiResponse
from app.schemas.overview import OverviewData

router = APIRouter(prefix="/overview", tags=["Overview"])


@router.get("", response_model=ApiResponse[OverviewData])
def get_overview():
    return ApiResponse[OverviewData](
        data=OverviewData(
            stats=mock.OVERVIEW_STATS,
            provider_health=mock.PROVIDER_HEALTH,
            recent_activity=mock.RECENT_ACTIVITY,
        )
    )
