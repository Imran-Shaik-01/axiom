from typing import Literal

from pydantic import BaseModel

HealthStatus = Literal["healthy", "warning", "limited"]
ActivityType = Literal["fallback", "warning", "connected", "error"]


class Stat(BaseModel):
    label: str
    value: str
    change: str
    positive: bool


class ProviderHealth(BaseModel):
    name: str
    used: int
    status: HealthStatus
    label: str


class Activity(BaseModel):
    id: int
    type: ActivityType
    title: str
    detail: str
    time: str


class OverviewData(BaseModel):
    stats: list[Stat]
    provider_health: list[ProviderHealth]
    recent_activity: list[Activity]
