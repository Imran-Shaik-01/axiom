from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import ApiResponse

router = APIRouter(tags=["System"])


class EchoRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=200)


class EchoData(BaseModel):
    message: str
    length: int


@router.post("/echo", response_model=ApiResponse[EchoData])
def echo(payload: EchoRequest):
    """Development helper that demonstrates request/response validation."""
    return ApiResponse[EchoData](
        data=EchoData(message=payload.message, length=len(payload.message))
    )
