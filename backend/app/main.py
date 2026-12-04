"""AgroMind FastAPI application."""
import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.database import mongo
from app.ml.model_manager import MODULES, get_model_manager

log = logging.getLogger("agromind")


def register_models(db) -> None:
    """Record deployed model versions in the registry (FR-069)."""
    mm = get_model_manager()
    for m in MODULES:
        st = mm.status(m)
        meta = mm.metadata(m)
        if meta and st["available"]:
            db.model_versions.update_one(
                {"model_name": meta.get("model_name"), "version": meta.get("version")},
                {"$setOnInsert": {"module": m, "model_name": meta.get("model_name"), "version": meta.get("version"),
                                  "metrics": meta.get("metrics"), "artefact_reference": f"{m}/{meta.get('artifact')}",
                                  "sha256": meta.get("sha256"), "created_at": datetime.now(UTC)}},
                upsert=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    if not getattr(app.state, "skip_db_init", False):
        db = mongo.init_db()
        register_models(db)
    yield
    mongo.close_db()


def create_app() -> FastAPI:
    s = get_settings()
    if s.environment == "production" and (s.jwt_secret == "change-me-in-env" or len(s.jwt_secret) < 32):
        raise RuntimeError("Set a strong JWT_SECRET (32+ characters) before running in production")
    app = FastAPI(title=s.app_name, version="1.0.0", lifespan=lifespan,
                  description="AgroMind - Intelligent Agricultural Decision Support System API. "
                              "Results are decision support, not guarantees.")
    app.add_middleware(CORSMiddleware, allow_origins=s.cors_origin_list, allow_credentials=False,
                       allow_methods=["GET", "POST", "PUT", "DELETE"], allow_headers=["Authorization", "Content-Type"])

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception):
        log.exception("unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Something went wrong on our side. Please try again."})

    @app.get("/api/v1/health", tags=["health"])
    def health():
        db_ok = True
        try:
            mongo.get_db().command("ping")
        except Exception:
            db_ok = False
        mm = get_model_manager()
        return {"status": "ok" if db_ok else "degraded", "database": "ok" if db_ok else "unreachable",
                "models": {m: mm.status(m)["available"] for m in MODULES}, "version": app.version,
                "time": datetime.now(UTC).isoformat()}

    @app.get("/", include_in_schema=False)
    def root():
        return {"name": s.app_name, "docs": "/docs", "health": "/api/v1/health"}

    app.include_router(api_router)
    return app


app = create_app()
