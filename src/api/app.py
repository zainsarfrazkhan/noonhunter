"""FastAPI application – main entry point."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import settings
from src.api.routes import ai, alerts, analytics, deals, products, tracking
from src.database.migrations import init_db
from src.utils.logger import get_logger

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup -> yield -> shutdown."""
    log.info("NoonHunter API starting up...")
    init_db()
    yield
    log.info("NoonHunter API shutting down.")


def create_app() -> FastAPI:
    """Factory that creates and configures the FastAPI app."""
    app = FastAPI(
        title="NoonHunter API",
        description=(
            "Ultimate AI-Powered Product Hunter for noon.com UAE\n\n"
            "Track prices, discover deals, get AI recommendations, and more!"
        ),
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routers
    prefix = "/api"
    app.include_router(products.router, prefix=prefix)
    app.include_router(tracking.router, prefix=prefix)
    app.include_router(deals.router, prefix=prefix)
    app.include_router(alerts.router, prefix=prefix)
    app.include_router(ai.router, prefix=prefix)
    app.include_router(analytics.router, prefix=prefix)

    @app.get("/", tags=["Health"])
    def root():
        return {
            "name": "NoonHunter API",
            "version": "1.0.0",
            "docs": "/docs",
            "status": "online",
        }

    @app.get("/health", tags=["Health"])
    def health():
        return {"status": "ok", "ai_enabled": settings.openai_enabled}

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.api.app:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.api_debug,
        log_level="info",
    )
