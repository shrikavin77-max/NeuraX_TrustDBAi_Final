"""
Main FastAPI Application Entry Point.
Serves the REST API and the modern interactive React web application.
"""

import os
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from app.core.request_limits import QueryBodyLimit
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from app.core.query_validator import QueryValidationError

from app.api.routes_query import router as query_router
from app.api.routes_database import router as db_router
from app.api.routes_history import router as history_router
from app.api.routes_settings import router as settings_router
from app.api.routes_hallucination import router as hallucination_router
from app.sample_data.init_databases import init_all
from app.config import PUBLIC_DEMO
from app.core.evidence_dna import signing_key
from app.core.public_demo import PublicDemo

from contextlib import asynccontextmanager

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_all()
    signing_key()
    yield

app = FastAPI(
    title="Local Database Question-Answering System",
    description="AI-powered assistant that converts natural language into safe, validated SQL queries and provides conversational answers.",
    version="1.0.0",
    docs_url=None if PUBLIC_DEMO else "/docs",
    redoc_url=None if PUBLIC_DEMO else "/redoc",
    openapi_url=None if PUBLIC_DEMO else "/openapi.json",
    lifespan=lifespan
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    # The application is designed for local use. Avoid wildcard origins with
    # credentialed requests; add an explicit trusted origin if deployment changes.
    allow_origins=[
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

# Register API Routers
app.include_router(query_router)
app.include_router(db_router)
app.include_router(history_router)
app.include_router(settings_router)
app.include_router(hallucination_router)

@app.middleware("http")
async def add_cache_control_headers(request: Request, call_next):
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response

# Serve static frontend files
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

@app.get("/")
async def serve_index():
    index_file = FRONTEND_DIR / "index.html"
    if index_file.exists():
        return FileResponse(
            str(index_file),
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0"
            }
        )
    return {
        "status": "online",
        "message": "Local Database Question-Answering System API is running.",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "1.0.0"}


@app.exception_handler(QueryValidationError)
async def query_error(request, exc):
    return JSONResponse(status_code=exc.status, content={"code": exc.code, "detail": str(exc)})


app.add_middleware(QueryBodyLimit)
if PUBLIC_DEMO:
    app.add_middleware(PublicDemo)


@app.exception_handler(RequestValidationError)
async def invalid_payload(request, exc):
    # Pydantic errors may otherwise echo credentials supplied in malformed input.
    return JSONResponse(status_code=422, content={"code": "INVALID_REQUEST", "detail": "Check request fields and types."})
