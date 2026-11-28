from fastapi import APIRouter

from app.schemas.response_schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse, summary="Health check")
async def health_check() -> HealthResponse:
    """Returns the operational status of the AI service."""
    return HealthResponse(status="ok", service="ai-interview-prep")
