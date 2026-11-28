from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import verify_internal_api_key
from app.schemas.request_schemas import GenerateRequest
from app.schemas.response_schemas import GenerateResponse
from app.services import ai_service, session_tracker

router = APIRouter()


@router.post(
    "/analyze",
    response_model=GenerateResponse,
    summary="Generate interview questions",
    dependencies=[Depends(verify_internal_api_key)],
)
async def analyze(request: GenerateRequest) -> GenerateResponse:
    """
    Accepts a resume and job metadata, calls Gemini to generate tailored
    interview questions, and returns them as structured JSON.

    Requires a valid `X-Internal-API-Key` header.
    """
    return await ai_service.generate_questions(request)


@router.get(
    "/status/{session_id}",
    summary="Get session processing status",
)
async def get_status(session_id: str) -> dict:
    """
    Returns the current processing status for a given session.
    Does not require authentication — safe to poll from the frontend.
    """
    session = await session_tracker.get_session_status(session_id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session '{session_id}' not found",
        )
    return session
