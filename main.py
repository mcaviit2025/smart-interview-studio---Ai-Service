from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import health, analysis
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan context manager."""
    # Startup
    import logging
    logging.basicConfig(level=settings.LOG_LEVEL)
    logger = logging.getLogger(__name__)
    logger.info("AI Interview Prep Service starting up...")
    logger.info(f"Log level: {settings.LOG_LEVEL}")
    yield
    # Shutdown
    logger.info("AI Interview Prep Service shutting down...")


app = FastAPI(
    title="AI Interview Prep Service",
    description="AI-powered interview question generation service using Google Gemini",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS Middleware — allow Spring Boot backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8080",   # Spring Boot backend
        "http://localhost:5173",   # Vite frontend (development)
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(health.router, prefix="/api/v1", tags=["Health"])
app.include_router(analysis.router, prefix="/api/v1", tags=["Analysis"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
