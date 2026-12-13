"""GovRAG FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from server.api.routes.admin import router as admin_router
from server.api.routes.audit import router as audit_router
from server.api.routes.query import router as query_router
from server.api.routes.users import router as users_router
from server.api.routes.auth import router as auth_router
from server.api.routes.system import system_router
from server.api.routes.ingestion import ingestion_router
from server.db.session import check_db_health, dispose_engines
from server.core.config import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.settings = settings
    yield
    await dispose_engines()


app = FastAPI(
    title="GovRAG API",
    description="Governed RAG & Heterogeneous Memory Platform",
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(system_router)
app.include_router(admin_router)
app.include_router(audit_router)
app.include_router(query_router)
app.include_router(users_router)
app.include_router(auth_router)
app.include_router(ingestion_router)


@app.get("/health")
async def health_check():
    db_status = await check_db_health()
    settings = get_settings()
    return {
        "status": "healthy",
        "service": "govrag-api",
        "version": "0.2.0",
        "cloud": settings.is_cloud,
        "gemini_configured": bool(settings.gemini_api_key),
        "groq_configured": bool(settings.groq_api_key),
        "database": db_status,
    }
