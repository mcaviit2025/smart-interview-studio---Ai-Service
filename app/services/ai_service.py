"""
AI service layer — wraps the Groq Async API for fast, questions-only generation.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime

from fastapi import HTTPException, status
from groq import AsyncGroq

from app.core.config import settings
from app.prompts.interview_prompts import SYSTEM_INSTRUCTION, build_interview_prompt
from app.schemas.request_schemas import GenerateRequest
from app.schemas.response_schemas import GenerateResponse, InterviewQuestion
from app.services.session_tracker import SessionStatus, track_session

logger = logging.getLogger(__name__)

_client: AsyncGroq | None = None


def _get_client() -> AsyncGroq:
    """Reuse a single AsyncGroq client across requests."""
    global _client
    if _client is None:
        _client = AsyncGroq(api_key=settings.GROQ_API_KEY)
    return _client


async def _call_groq_api(prompt: str, question_count: int) -> str:
    """Invoke Groq API in JSON mode for fast, structured output."""
    api_key = settings.GROQ_API_KEY
    if not api_key or "your_new_groq" in api_key or "dummy" in api_key:
        logger.warning("No valid GROQ_API_KEY provided; returning mock questions.")
        return _generate_mock_questions_json(question_count)

    client = _get_client()
    completion = await client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_INSTRUCTION},
            {"role": "user", "content": prompt},
        ],
        temperature=settings.GROQ_TEMPERATURE,
        max_tokens=settings.GROQ_MAX_OUTPUT_TOKENS,
        response_format={"type": "json_object"},
    )
    return completion.choices[0].message.content or "{}"


def _generate_mock_questions_json(question_count: int) -> str:
    """Fallback mock questions when API key is unconfigured."""
    base = [
        {"question": "How do you design idempotent REST APIs for distributed services?", "difficulty": "medium", "type": "technical"},
        {"question": "Tell me about a time you resolved a critical production bottleneck.", "difficulty": "medium", "type": "behavioral"},
        {"question": "If a downstream dependency starts timing out under peak load, how do you protect your service?", "difficulty": "hard", "type": "situational"},
    ]
    sample = [base[i % len(base)] for i in range(question_count)]
    return json.dumps({"questions": sample})


async def generate_questions(request: GenerateRequest) -> GenerateResponse:
    session_id = request.session_id

    prompt = build_interview_prompt(
        resume_text=request.resume_text,
        job_role=request.job_role,
        experience_level=request.experience_level,
        technologies=request.technologies,
        question_count=request.question_count,
        question_types=request.question_types,
        max_resume_chars=settings.MAX_RESUME_CHARS,
    )

    await track_session(
        session_id,
        SessionStatus.PROCESSING,
        stage="groq_call",
        percentage=30,
        message="Generating interview questions...",
    )

    try:
        raw_text = await _call_groq_api(prompt, request.question_count)
    except Exception as exc:
        logger.exception("Groq API call failed for session %s", session_id)
        await track_session(
            session_id,
            SessionStatus.FAILED,
            stage="groq_call",
            percentage=0,
            message=f"Groq API error: {exc}",
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Groq API error: {exc}",
        ) from exc

    try:
        data = json.loads(raw_text)
        questions_data = data["questions"] if isinstance(data, dict) else data
        questions = [InterviewQuestion(**q) for q in questions_data]
    except Exception as exc:
        logger.exception("Failed to parse/validate Groq response for session %s", session_id)
        await track_session(
            session_id,
            SessionStatus.FAILED,
            stage="validation",
            percentage=0,
            message=f"Response parsing/validation failed: {exc}",
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid response format from Groq: {exc}",
        ) from exc

    await track_session(
        session_id,
        SessionStatus.COMPLETED,
        stage="done",
        percentage=100,
        message="Questions generated successfully.",
    )

    return GenerateResponse(
        session_id=session_id,
        questions=questions,
        generated_at=datetime.utcnow(),
    )