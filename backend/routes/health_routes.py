from flask import Blueprint, jsonify
from backend.ai.ollama_client import OllamaClient

health_bp = Blueprint("health", __name__)
ollama_client = OllamaClient()

@health_bp.route("/api/health", methods=["GET"])
def health_check():
    status = ollama_client.check_health()
    return jsonify({
        "status": "healthy",
        "backend": True,
        "ollama": status.get("ollama", False),
        "model": status.get("model", "qwen2.5-coder:3b"),
        "model_available": status.get("model_available", False),
        "available_models": status.get("available_models", [])
    }), 200
