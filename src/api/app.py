"""FastAPI application – main entry point."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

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
    def root(request: Request):
        hostname = request.url.hostname or "localhost"
        dashboard_url = f"{request.url.scheme}://{hostname}:8501"
        payload = {
            "name": "NoonHunter API",
            "version": "1.0.0",
            "docs": "/docs",
            "dashboard": dashboard_url,
            "status": "online",
        }
        accepts_html = "text/html" in request.headers.get("accept", "").lower()
        if accepts_html:
            return HTMLResponse(
                content=f"""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>NoonHunter</title>
  <style>
    :root {{
      color-scheme: dark;
      --bg: #0f172a;
      --card: #111827;
      --text: #e5e7eb;
      --muted: #94a3b8;
      --primary: #f97316;
      --secondary: #22c55e;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      min-height: 100vh;
      font-family: Arial, sans-serif;
      background: linear-gradient(160deg, #020617 0%, #0f172a 55%, #1e293b 100%);
      color: var(--text);
      display: grid;
      place-items: center;
      padding: 24px;
    }}
    main {{
      width: min(720px, 100%);
      background: rgba(17, 24, 39, 0.92);
      border: 1px solid rgba(148, 163, 184, 0.2);
      border-radius: 20px;
      padding: 32px;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.35);
    }}
    h1 {{ margin: 0 0 12px; font-size: 2rem; }}
    p {{ color: var(--muted); line-height: 1.6; }}
    .actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      margin: 24px 0;
    }}
    a {{
      text-decoration: none;
      color: white;
      font-weight: 700;
      border-radius: 999px;
      padding: 12px 18px;
      display: inline-block;
    }}
    .primary {{ background: var(--primary); }}
    .secondary {{ background: var(--secondary); color: #052e16; }}
    .ghost {{
      background: transparent;
      border: 1px solid rgba(148, 163, 184, 0.3);
      color: var(--text);
    }}
    ul {{
      margin: 20px 0 0;
      padding-left: 18px;
      color: var(--muted);
    }}
    code {{
      color: var(--text);
      background: rgba(15, 23, 42, 0.85);
      padding: 2px 6px;
      border-radius: 6px;
    }}
  </style>
</head>
<body>
  <main>
    <h1>🛒 NoonHunter</h1>
    <p>Review the project from one local entrypoint. Use the dashboard for the UI and Swagger for the API.</p>
    <div class="actions">
      <a class="primary" href="{dashboard_url}" target="_blank" rel="noreferrer">Open Dashboard</a>
      <a class="secondary" href="/docs" target="_blank" rel="noreferrer">Open API Docs</a>
      <a class="ghost" href="/health" target="_blank" rel="noreferrer">Health JSON</a>
    </div>
    <ul>
      <li>API status: <code>{payload["status"]}</code></li>
      <li>API version: <code>{payload["version"]}</code></li>
      <li>Dashboard URL: <code>{dashboard_url}</code></li>
    </ul>
  </main>
</body>
</html>
""".strip()
            )
        return payload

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
