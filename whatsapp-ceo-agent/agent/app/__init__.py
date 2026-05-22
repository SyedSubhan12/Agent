from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app
from app.config import settings

def create_app() -> FastAPI:
    app = FastAPI(
        title="WhatsApp CEO AI Agent",
        description="AI-powered CEO assistant for WhatsApp",
        version="1.0.0",
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include routes
    from app.main import router as agent_router
    app.include_router(agent_router, prefix="/agent", tags=["agent"])

    from app.admin import router as admin_router
    app.include_router(admin_router, prefix="/admin", tags=["admin"])

    # Health check
    @app.get("/health")
    async def health_check():
        return {"status": "healthy", "mode": settings.AGENT_MODE}

    # Prometheus metrics
    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)

    return app

app = create_app()
