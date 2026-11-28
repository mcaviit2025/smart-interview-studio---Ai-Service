from __future__ import annotations

from pydantic import BaseModel, Field

from app.core.config import settings


class GenerateRequest(BaseModel):
    """Request body for the /api/v1/analyze endpoint."""

    session_id: str = Field(..., description="Unique session identifier")
    resume_text: str = Field(..., description="Raw text extracted from the candidate's resume")
    job_role: str = Field(..., description="Target job role (e.g. 'Backend Engineer')")
    experience_level: str = Field(
        ...,
        description="Candidate experience level: fresher | junior | mid | senior | lead",
    )
    technologies: list[str] = Field(
        default_factory=list,
        description="List of technologies/skills to focus on",
    )
    question_count: int = Field(
        default=settings.DEFAULT_QUESTION_COUNT,
        ge=1,
        le=settings.MAX_QUESTION_COUNT,
        description="Number of questions to generate",
    )
    question_types: list[str] = Field(
        default_factory=lambda: ["technical", "behavioral", "situational"],
        description="Types of questions to include",
    )