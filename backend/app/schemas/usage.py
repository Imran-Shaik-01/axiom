from pydantic import BaseModel

from app.schemas.overview import HealthStatus


class UsageProviderInfo(BaseModel):
    key: str
    name: str


class UsagePoint(BaseModel):
    date: str
    # provider key -> thousands of tokens
    values: dict[str, int]


class BreakdownRow(BaseModel):
    name: str
    tokens: str
    requests: int
    used: int
    status: HealthStatus
    label: str


class UsageData(BaseModel):
    days: int
    providers: list[UsageProviderInfo]
    points: list[UsagePoint]
    breakdown: list[BreakdownRow]
