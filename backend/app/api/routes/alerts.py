from fastapi import APIRouter

from app.data import mock
from app.schemas.alerts import AlertSeverity, AlertsData
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("", response_model=ApiResponse[AlertsData])
def list_alerts(severity: AlertSeverity | None = None):
    alerts = [a for a in mock.ALERTS if severity is None or a["severity"] == severity]
    return ApiResponse[AlertsData](
        data=AlertsData(
            alerts=alerts,
            unread_count=sum(1 for a in alerts if not a["read"]),
        )
    )
