"""
In-memory session tracker for AI generation jobs.
Uses an asyncio.Lock to ensure safe concurrent access.
"""
from __future__ import annotations

import asyncio
from enum import Enum
from typing import Optional


class SessionStatus(str, Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


# In-memory store: session_id -> session dict
_sessions: dict[str, dict] = {}
_lock = asyncio.Lock()


async def track_session(
    session_id: str,
    status: SessionStatus,
    stage: str = "",
    percentage: int = 0,
    message: str = "",
) -> None:
    """Create or update a session record."""
    async with _lock:
        _sessions[session_id] = {
            "session_id": session_id,
            "status": status.value,
            "stage": stage,
            "percentage": percentage,
            "message": message,
        }


async def get_session_status(session_id: str) -> Optional[dict]:
    """Return the current status dict for a session, or None if not found."""
    async with _lock:
        return _sessions.get(session_id)


async def clear_session(session_id: str) -> None:
    """Remove a session record from the store."""
    async with _lock:
        _sessions.pop(session_id, None)
