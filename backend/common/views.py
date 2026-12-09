"""Health, readiness and capability endpoints.

These views are intentionally public and unthrottled so load balancers and
uptime checks can call them. They must never expose secrets.
"""
import logging

from django.conf import settings
from django.db import connection
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
    throttle_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

logger = logging.getLogger(__name__)

APP_VERSION = getattr(settings, "APP_VERSION", "1.0.0")


def public_api_view(methods):
    """Unauthenticated, unthrottled DRF function view.

    DRF requires @api_view to be the OUTERMOST decorator, so the attribute
    decorators are applied to the plain function first and api_view last.
    """

    def decorator(func):
        func = throttle_classes([])(func)
        func = permission_classes([AllowAny])(func)
        func = authentication_classes([])(func)
        return api_view(methods)(func)

    return decorator


@public_api_view(["GET"])
def live(request):
    """Liveness: the process is running."""
    return Response({"status": "ok"})


@public_api_view(["GET"])
def ready(request):
    """Readiness: critical dependencies are reachable."""
    db_ok = True
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:  # noqa: BLE001 - never leak details to the client
        logger.exception("Readiness check: database unreachable")
        db_ok = False

    payload = {
        "status": "ok" if db_ok else "unavailable",
        "database": "ok" if db_ok else "error",
        "version": APP_VERSION,
    }
    return Response(payload, status=200 if db_ok else 503)


@public_api_view(["GET"])
def capabilities(request):
    """Frontend capability flags. No secret values are returned."""
    provider = getattr(settings, "LLM_PROVIDER", "gemini")
    if provider == "gemini":
        provider_configured = bool(getattr(settings, "GEMINI_API_KEY", ""))
    elif provider == "ollama":
        provider_configured = bool(getattr(settings, "OLLAMA_BASE_URL", ""))
    else:
        provider_configured = False

    return Response(
        {
            "llm_provider": provider,
            "llm_configured": provider_configured,
            "ai_generation_enabled": getattr(settings, "AI_GENERATION_ENABLED", True),
            "streaming_enabled": getattr(settings, "STREAMING_ENABLED", True),
            "reranker_enabled": getattr(settings, "RERANKER_ENABLED", False),
            "max_upload_bytes": getattr(settings, "MAX_UPLOAD_BYTES", 5 * 1024 * 1024),
            "max_pdf_pages": getattr(settings, "MAX_PDF_PAGES", 20),
            "supported_file_types": ["pdf", "docx", "txt", "csv"],
            "deployment_mode": getattr(settings, "DEPLOYMENT_MODE", "local"),
            "version": APP_VERSION,
        }
    )