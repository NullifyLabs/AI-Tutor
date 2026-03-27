"""FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from sqlalchemy import text

from app.config import get_settings
from app.database import engine

settings = get_settings()

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan events."""
    # Startup
    logger.info("Starting AI Trainer API...")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Debug mode: {settings.debug}")

    # Test database connection
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        logger.info("Database connection established")
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        raise

    yield

    # Shutdown
    logger.info("Shutting down AI Trainer API...")
    await engine.dispose()
    logger.info("Database connections closed")


app = FastAPI(
    title="AI Trainer API",
    description="AI-powered programming education platform",
    version="0.1.0",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global exception handler for unhandled errors
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle unexpected errors with RFC 7807 format."""
    logger.error(f"Unhandled error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "data": None,
            "error": {
                "type": "internal_server_error",
                "title": "Internal Server Error",
                "status": 500,
                "detail": "An unexpected error occurred" if not settings.debug else str(exc),
                "instance": str(request.url),
            },
        },
    )


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/api/v1")
async def api_root() -> dict[str, str]:
    """API root endpoint."""
    return {"message": "AI Trainer API v1", "docs": "/docs"}


# Include routers from modules
from app.modules.auth.router import router as auth_router
from app.modules.users.router import router as users_router
from app.modules.courses.router import router as courses_router
from app.modules.quizzes.router import router as quizzes_router
from app.modules.execution.router import router as execution_router
from app.modules.projects.router import router as projects_router
from app.modules.tutor.router import router as tutor_router

app.include_router(auth_router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(users_router, prefix="/api/v1/users", tags=["users"])
app.include_router(courses_router, prefix="/api/v1/courses", tags=["courses"])
app.include_router(quizzes_router, prefix="/api/v1/quizzes", tags=["quizzes"])
app.include_router(execution_router, prefix="/api/v1/execute", tags=["execution"])
app.include_router(projects_router, prefix="/api/v1/projects", tags=["projects"])
app.include_router(tutor_router, prefix="/api/v1/tutor", tags=["tutor"])
