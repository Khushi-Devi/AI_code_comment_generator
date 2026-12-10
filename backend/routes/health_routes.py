"""Health and local Ollama model status endpoints."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from backend.ai.ollama_client import OllamaClient
from backend.config import SUPPORTED_COMMENT_STYLES, SUPPORTED_LANGUAGES, settings

health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.get("/health")
def get_health():
    """Return service health and supported language/style capabilities."""
    return jsonify(
        {
            "status": "ok",
            "service": "JOVAC Studio",
            "supported_languages": list(SUPPORTED_LANGUAGES),
            "supported_styles": list(SUPPORTED_COMMENT_STYLES),
            "default_model": settings.ollama_model,
            "ollama_endpoint": settings.ollama_base_url,
        }
    )


@health_bp.get("/model-status")
def get_model_status():
    """Check local Ollama connectivity and whether the configured model is installed."""
    model_override = request.args.get("model")
    client = OllamaClient()
    status = client.check_status(model_override=model_override)
    return jsonify(status), 200
