"""Main FastAPI application for GovRAG."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from govrag.api.routes.admin import router as admin_router
from govrag.api.routes.audit import router as audit_router
from govrag.api.routes.query import router as query_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup tasks
    yield
    # Shutdown tasks


app = FastAPI(
    title="GovRAG API",
    description="Governed RAG & Heterogeneous Memory Platform API",
    version="0.1.0",
    lifespan=lifespan,
)

# Enable CORS for the React UI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(admin_router)
app.include_router(audit_router)
app.include_router(query_router)


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "govrag-api"}
