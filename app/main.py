"""FastAPI application entry point - production-ready AI RAG microservice."""

import os
import logging
import uuid

# Disable ChromaDB telemetry before any Chroma import
os.environ["ANONYMIZED_TELEMETRY"] = "False"

from contextlib import asynccontextmanager

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.config import settings
from app.api.routes import api_router
from app.core.logging_config import setup_logging

# Configure logging first
setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Ensure data directories exist on startup; log startup/shutdown."""
    logger.info("Starting up: %s v%s", settings.app_name, __version__)
    settings.chroma_path.mkdir(parents=True, exist_ok=True)
    settings.feedback_path.parent.mkdir(parents=True, exist_ok=True)
    settings.memory_path.mkdir(parents=True, exist_ok=True)
    settings.conversations_path.mkdir(parents=True, exist_ok=True)
    yield
    logger.info("Shutting down")


app = FastAPI(
    title=settings.app_name,
    version=__version__,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    """Add or propagate X-Request-ID for tracing."""
    header = settings.request_id_header
    request_id = request.headers.get(header) or str(uuid.uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers[header] = request_id
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)

# Static files and UI
STATIC_DIR = Path(__file__).resolve().parent / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def index():
    """Serve main website (ask Q&A)."""
    return FileResponse(STATIC_DIR / "index.html")


def _is_admin(request: Request) -> bool:
    """Check if the current request has admin cookie."""
    return request.cookies.get("admin_auth") == "ok"


@app.get("/admin/login")
def admin_login_page(request: Request):
    """Admin login page."""
    if _is_admin(request):
        return RedirectResponse(url="/admin/feedback", status_code=302)
    return FileResponse(STATIC_DIR / "admin-login.html")


@app.post("/admin/login")
async def admin_login(request: Request):
    """Handle admin login form submission."""
    form = await request.form()
    username = form.get("username", "")
    password = form.get("password", "")
    if username == settings.admin_username and password == settings.admin_password:
        response = RedirectResponse(url="/admin/feedback", status_code=302)
        # Simple cookie-based admin session
        response.set_cookie(
            "admin_auth",
            "ok",
            httponly=True,
            path="/",
            max_age=7 * 24 * 60 * 60,
        )
        return response
    return RedirectResponse(url="/admin/login?error=1", status_code=302)


@app.get("/admin/logout")
def admin_logout():
    """Clear admin cookie and redirect to login."""
    response = RedirectResponse(url="/admin/login", status_code=302)
    # Use same path as login cookie so it actually clears
    response.delete_cookie("admin_auth", path="/")
    return response


@app.get("/admin")
def admin(request: Request):
    """Redirect to admin Feedback page (requires login)."""
    if not _is_admin(request):
        return RedirectResponse(url="/admin/login", status_code=302)
    return RedirectResponse(url="/admin/feedback", status_code=302)


@app.get("/admin/feedback")
def admin_feedback(request: Request):
    """Admin – Feedback page."""
    if not _is_admin(request):
        return RedirectResponse(url="/admin/login", status_code=302)
    return FileResponse(STATIC_DIR / "admin-feedback.html")


@app.get("/admin/train")
def admin_train(request: Request):
    """Admin – Train page."""
    if not _is_admin(request):
        return RedirectResponse(url="/admin/login", status_code=302)
    return FileResponse(STATIC_DIR / "admin-train.html")


@app.post("/admin/reset")
async def admin_reset(request: Request):
    """
    Danger: Clear all stored data (vector store, feedback, user memory & conversations).
    Admin only.
    """
    if not _is_admin(request):
        return JSONResponse({"ok": False, "message": "Not authorized"}, status_code=403)
    # Clear Chroma vector store directory
    chroma_dir = settings.chroma_path
    if chroma_dir.exists() and chroma_dir.is_dir():
        for child in chroma_dir.iterdir():
            if child.is_file():
                child.unlink(missing_ok=True)
            elif child.is_dir():
                for sub in child.rglob("*"):
                    if sub.is_file():
                        sub.unlink(missing_ok=True)
                sub_dirs = sorted([p for p in child.rglob("*") if p.is_dir()], reverse=True)
                for d in sub_dirs:
                    d.rmdir()
                child.rmdir()
    # Clear feedback file
    fb_path = settings.feedback_path
    if fb_path.exists():
        fb_path.unlink(missing_ok=True)
    # Clear memory and conversations
    for base in (settings.memory_path, settings.conversations_path):
        if base.exists() and base.is_dir():
            for sub in base.rglob("*"):
                if sub.is_file():
                    sub.unlink(missing_ok=True)
            sub_dirs = sorted([p for p in base.rglob("*") if p.is_dir()], reverse=True)
            for d in sub_dirs:
                d.rmdir()
    return {"ok": True, "message": "All memory cleared."}


@app.get("/health")
def health() -> dict:
    """Liveness: service is running."""
    return {"status": "ok", "version": __version__}


@app.get("/ready")
def ready() -> dict:
    """Readiness: app and data dirs are ready (Ollama may still be separate)."""
    return {
        "status": "ready",
        "version": __version__,
        "chroma_path": str(settings.chroma_path),
    }
