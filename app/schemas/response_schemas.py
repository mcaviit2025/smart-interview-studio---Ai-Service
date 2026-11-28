from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class InterviewQuestion(BaseModel):
    """A single interview question (no answers or explanations)."""

    question: str = Field(..., description="The interview question text")
    difficulty: Literal["easy", "medium", "hard"] = Field(
        ..., description="Difficulty level of the question"
    )
    type: Literal["technical", "behavioral", "situational"] = Field(
        ..., description="Category of the question"
    )


class GenerateResponse(BaseModel):
    """Response returned by the /api/v1/analyze endpoint."""

    session_id: str = Field(..., description="Session identifier this response belongs to")
    questions: list[InterviewQuestion] = Field(
        ..., description="Generated interview questions"
    )
    generated_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="UTC timestamp when the questions were generated",
    )


class ProgressEvent(BaseModel):
    """Server-Sent Event payload for streaming progress updates."""

    session_id: str = Field(..., description="Session being tracked")
    stage: str = Field(..., description="Current processing stage name")
    message: str = Field(..., description="Human-readable progress message")
    percentage: int = Field(..., ge=0, le=100, description="Completion percentage (0-100)")


class HealthResponse(BaseModel):
    """Response returned by the /health endpoint."""

    status: str = Field(..., description="Service status")
    service: str = Field(..., description="Service name")