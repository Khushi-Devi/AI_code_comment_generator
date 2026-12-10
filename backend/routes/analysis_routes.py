"""Static AST/CST code analysis endpoint."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from backend.analyzers.ast_analyzer import ASTAnalyzer
from backend.config import settings
from backend.parsers.detect import UnsupportedLanguageError

analysis_bp = Blueprint("analysis", __name__, url_prefix="/api")


@analysis_bp.post("/analyze")
def analyze_code():
    """Analyze source code structure, complexity, algorithmic signals, and comment priorities."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Request body must be valid JSON."}), 400

    code = payload.get("code")
    if not isinstance(code, str) or not code.strip():
        return jsonify({"error": "Field 'code' is required and cannot be empty."}), 400
    if len(code) > settings.max_code_chars:
        return (
            jsonify(
                {
                    "error": f"Source code exceeds maximum allowed length of {settings.max_code_chars} characters."
                }
            ),
            400,
        )

    filename = payload.get("filename")
    explicit_language = payload.get("language")

    try:
        result = ASTAnalyzer().analyze(
            code=code,
            filename=filename if isinstance(filename, str) else None,
            explicit_language=explicit_language if isinstance(explicit_language, str) else None,
        )
    except UnsupportedLanguageError as exc:
        return jsonify({"error": str(exc)}), 400
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(result.to_dict()), 200
