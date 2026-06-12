"""Health routes — /api/health, /api/health/degraded-services."""

import logging
import time
from typing import Any, Dict, List

import httpx
from fastapi import APIRouter, Request

from core.constants import DEFAULT_HOST

logger = logging.getLogger(__name__)

_APP_START_TIME: float = time.time()


def setup_health_routes() -> APIRouter:
    router = APIRouter(tags=["health"])

    async def _check_database() -> Dict[str, str]:
        try:
            from core.database import SessionLocal
            db = SessionLocal()
            try:
                db.execute(__import__("sqlalchemy").text("SELECT 1"))
                return {"status": "ok"}
            finally:
                db.close()
        except Exception as e:
            return {"status": "error", "detail": str(e)}

    async def _check_chromadb() -> Dict[str, str]:
        try:
            from src.rag_singleton import rag_instance
            if rag_instance is not None and getattr(rag_instance, "healthy", False):
                return {"status": "ok"}
            import os
            host = os.getenv("CHROMADB_HOST", "localhost")
            port = os.getenv("CHROMADB_PORT", "8100")
            async with httpx.AsyncClient(timeout=3) as client:
                r = await client.get(f"http://{host}:{port}/api/v1/heartbeat")
                if r.status_code == 200:
                    return {"status": "ok"}
            return {"status": "unavailable", "detail": f"ChromaDB at {host}:{port} not responding"}
        except Exception:
            return {"status": "unavailable", "detail": "ChromaDB not reachable"}

    async def _check_ollama() -> Dict[str, str]:
        try:
            import os
            base = os.getenv("OLLAMA_BASE_URL", f"http://{DEFAULT_HOST}:11434/v1")
            ollama_root = base.replace("/v1", "")
            async with httpx.AsyncClient(timeout=3) as client:
                r = await client.get(f"{ollama_root}/api/tags")
                if r.status_code == 200:
                    models = [m["name"] for m in r.json().get("models", [])]
                    return {"status": "ok", "detail": f"{len(models)} model(s) available"}
            return {"status": "unreachable", "detail": "Ollama not responding"}
        except Exception:
            return {"status": "unreachable", "detail": "Ollama not reachable"}

    async def _check_embeddings() -> Dict[str, str]:
        try:
            from src.embeddings import get_embeddings_info
            info = get_embeddings_info()
            return {"status": "ok", "detail": info}
        except ImportError:
            pass
        try:
            from src.embeddings import _provider
            if _provider:
                return {"status": "ok", "detail": str(_provider)}
            return {"status": "fallback", "detail": "Using local FastEmbed"}
        except Exception:
            return {"status": "fallback", "detail": "Using local FastEmbed"}

    async def _check_searxng() -> Dict[str, str]:
        try:
            import os
            url = os.getenv("SEARXNG_INSTANCE", "http://localhost:8080")
            async with httpx.AsyncClient(timeout=3) as client:
                r = await client.get(f"{url}/healthz")
                if r.status_code == 200:
                    return {"status": "ok"}
            return {"status": "unavailable", "detail": f"SearXNG at {url} not responding"}
        except Exception:
            return {"status": "unavailable", "detail": "SearXNG not reachable"}

    @router.get("/api/health")
    async def health_check(request: Request) -> Dict[str, Any]:
        subsystems = {
            "database": await _check_database(),
            "chromadb": await _check_chromadb(),
            "ollama": await _check_ollama(),
            "embeddings": await _check_embeddings(),
            "searxng": await _check_searxng(),
        }

        statuses = [s["status"] for s in subsystems.values()]
        if all(s == "ok" for s in statuses):
            overall = "healthy"
        elif subsystems["database"]["status"] != "ok":
            overall = "unhealthy"
        else:
            overall = "degraded"

        return {
            "status": overall,
            "uptime_seconds": round(time.time() - _APP_START_TIME, 1),
            "subsystems": subsystems,
        }

    @router.get("/api/health/degraded-services")
    async def degraded_services(request: Request) -> Dict[str, List[str]]:
        subsystems = {
            "chromadb": await _check_chromadb(),
            "ollama": await _check_ollama(),
            "searxng": await _check_searxng(),
        }
        degraded = [
            name for name, info in subsystems.items()
            if info["status"] not in ("ok",)
        ]
        return {"degraded": degraded}

    return router
