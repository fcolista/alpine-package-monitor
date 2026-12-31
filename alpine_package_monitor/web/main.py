"""FastAPI web server for alpine-package-monitor."""

from __future__ import annotations

import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader

from ..config import DEFAULT_CONFIG_PATH, AppConfig
from ..main import run_monitor_async

logger = logging.getLogger(__name__)

# Global config (loaded at startup)
_config: AppConfig | None = None

# Setup Jinja2 environment manually to avoid cache issues
BASE_DIR = Path(__file__).parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

_jinja_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=True,
    cache_size=0,  # Disable cache to avoid tuple key issues
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load config on startup."""
    global _config
    try:
        _config = AppConfig.from_file(DEFAULT_CONFIG_PATH)
        logger.info("Config loaded successfully")
    except SystemExit as exc:
        logger.error("Failed to load config: %s", exc)
        _config = None
    yield


app = FastAPI(
    title="Alpine Package Monitor",
    description="Monitor Alpine Linux aports packages for new upstream versions",
    version="1.0.0",
    lifespan=lifespan,
)

# Static files
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def _render_template(template_name: str, context: dict) -> HTMLResponse:
    """Render template using manual Jinja2 environment."""
    # Add FastAPI/Starlette helpers to context

    def url_for(request: Request, name: str, **path_params) -> str:
        return request.url_for(name, **path_params)

    enhanced_context = {
        **context,
        "url_for": lambda name, **params: url_for(context.get("request"), name, **params) if context.get("request") else "#",
    }
    template = _jinja_env.get_template(template_name)
    html = template.render(**enhanced_context)
    return HTMLResponse(content=html)


def _get_config() -> AppConfig:
    if _config is None:
        raise RuntimeError("Config not loaded")
    return _config


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Main dashboard page."""
    return _render_template(
        "dashboard.html",
        {"request": request, "config_loaded": _config is not None},
    )


@app.get("/api/status")
async def status():
    """Health check endpoint."""
    return {"status": "ok", "config_loaded": _config is not None}


@app.post("/api/run")
async def run_check(request: Request):
    """Trigger a package check."""
    if _config is None:
        return JSONResponse({"error": "Config not loaded"}, status_code=500)

    try:
        body = await request.json()
    except json.JSONDecodeError:
        body = {}

    dry_run = body.get("dry_run", False)
    output_format = body.get("format", "json")

    try:
        results = await run_monitor_async(
            config=_config,
            output_format=output_format,
            dry_run=dry_run,
        )
        return JSONResponse(results)
    except Exception as exc:
        logger.exception("Check failed")
        return JSONResponse({"error": str(exc)}, status_code=500)


@app.get("/api/config")
async def get_config():
    """Return current config (sanitized)."""
    if _config is None:
        return JSONResponse({"error": "Config not loaded"}, status_code=500)

    return {
        "maintainer": _config.maintainer,
        "aports_dir": _config.aports_dir,
        "distribution": _config.distribution,
        "check_interval_days": _config.check_interval_days,
        "telegram_configured": bool(_config.telegram_bot_token and _config.telegram_chat_id),
    }