"""
Parasitis - ERP v3
Main FastAPI application
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.config import settings
from backend.common import get_logger

logger = get_logger("chef.main")


# ── Lifespan events ──
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events"""
    # Startup
    logger.info(f"Demarrage {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"   Mode: {'DEBUG' if settings.DEBUG else 'PRODUCTION'}")
    logger.info(f"   Database: {settings.DATABASE_URL}")
    
    yield
    
    # Shutdown
    logger.info("Arret de l'application")


# ── Create app ──
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="ERP complet pour orchestration workflows",
    debug=settings.DEBUG,
    lifespan=lifespan,
)


# ── Middleware CORS ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Exception handlers ──
@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle all unhandled exceptions"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


# ── Health check ──
@app.get("/health", tags=["System"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }


# ── Root ──
@app.get("/", tags=["System"])
async def root():
    """Root endpoint - redirects to docs"""
    return {
        "message": f"Bienvenue dans {settings.APP_NAME}",
        "version": settings.APP_VERSION,
        "docs": "/docs",
    }


# ── Import routers ──
from backend.modules.auth.router import router as auth_router
from backend.modules.workflows.router import router as workflows_router
from backend.modules.dashboard.router import router as dashboard_router
from backend.modules.settings.router import router as settings_router
from backend.modules.webhooks.router import router as webhooks_router

app.include_router(auth_router)
app.include_router(workflows_router)
app.include_router(dashboard_router)
app.include_router(settings_router)
app.include_router(webhooks_router)


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "backend.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )
