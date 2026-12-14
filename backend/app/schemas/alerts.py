from typing import Literal

from pydantic import BaseModel

AlertSeverity = Literal["warning", "error", "fallback", "info"]


class Alert(BaseModel):
    id: int
    severity: AlertSeverity
    title: str
    detail: str
    provider: str
    time: str
    read: bool


class AlertsData(BaseModel):
    alerts: list[Alert]
    unread_count: int
