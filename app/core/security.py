from fastapi import Security, HTTPException, status
from fastapi.security import APIKeyHeader

from app.core.config import settings

API_KEY_HEADER = APIKeyHeader(name="X-Internal-API-Key", auto_error=False)


async def verify_internal_api_key(api_key: str = Security(API_KEY_HEADER)) -> str:
    """
    FastAPI dependency that validates the X-Internal-API-Key header.
    Used to authenticate calls originating from the Spring Boot backend.
    Raises HTTP 401 if the key is missing or invalid.
    """
    if not api_key or api_key != settings.INTERNAL_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing Internal API Key",
            headers={"WWW-Authenticate": "ApiKey"},
        )
    return api_key
