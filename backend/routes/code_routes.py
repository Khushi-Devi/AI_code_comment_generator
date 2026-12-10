"""Comment generation and code-integrity validation endpoints."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from backend.ai.comment_generator import (
    AIResponseParseError,
    CommentGenerator,
    IntegrityValidationError,
)
from backend.ai.ollama_client import (
    OllamaConnectionError,
    OllamaError,
    OllamaModelMissingError,
    OllamaTimeoutError,
)
from backend.config import settings
from backend.parsers.detect import UnsupportedLanguageError, detect_language
from backend.validators.output_validator import OutputValidator

code_bp = Blueprint("code", __name__, url_prefix="/api")


@code_bp.post("/generate-comments")
def generate_comments():
    """Run AST-guided local AI comment generation with code-integrity validation."""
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
    style = payload.get("style", "short")
    model_override = payload.get("model")

    if not isinstance(style, str):
        return jsonify({"error": "Field 'style' must be a string."}), 400

    generator = CommentGenerator()
    try:
        result = generator.generate(
            code=code,
            filename=filename if isinstance(filename, str) else None,
            explicit_language=explicit_language if isinstance(explicit_language, str) else None,
            style=style,
            model_override=model_override.strip() if isinstance(model_override, str) and model_override.strip() else None,
        )
    except UnsupportedLanguageError as exc:
        return jsonify({"error": str(exc)}), 400
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except OllamaConnectionError as exc:
        return (
            jsonify(
                {
                    "error": str(exc),
                    "code": "OLLAMA_UNREACHABLE",
                    "endpoint": settings.ollama_base_url,
                }
            ),
            503,
        )
    except OllamaModelMissingError as exc:
        return (
            jsonify(
                {
                    "error": str(exc),
                    "code": "MODEL_MISSING",
                    "configured_model": model_override or settings.ollama_model,
                    "pull_command": f"ollama pull {model_override or settings.ollama_model}",
                }
            ),
            424,
        )
    except OllamaTimeoutError as exc:
        return (
            jsonify(
                {
                    "error": str(exc),
                    "code": "OLLAMA_TIMEOUT",
                }
            ),
            504,
        )
    except AIResponseParseError as exc:
        return (
            jsonify(
                {
                    "error": str(exc),
                    "code": "AI_RESPONSE_INVALID",
                }
            ),
            502,
        )
    except OllamaError as exc:
        return (
            jsonify(
                {
                    "error": str(exc),
                    "code": "OLLAMA_ERROR",
                }
            ),
            502,
        )
    except IntegrityValidationError as exc:
        return (
            jsonify(
                {
                    "error": str(exc),
                    "code": "INTEGRITY_VALIDATION_FAILED",
                    "validation": exc.validation.to_dict(),
                }
            ),
            422,
        )

    return jsonify(result), 200


@code_bp.post("/validate")
def validate_code():
    """Validate syntax and executable code integrity between original and generated code."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Request body must be valid JSON."}), 400

    original_code = payload.get("original_code")
    generated_code = payload.get("generated_code")
    if not isinstance(original_code, str) or not original_code.strip():
        return jsonify({"error": "Field 'original_code' is required and cannot be empty."}), 400
    if not isinstance(generated_code, str) or not generated_code.strip():
        return jsonify({"error": "Field 'generated_code' is required and cannot be empty."}), 400

    filename = payload.get("filename")
    explicit_language = payload.get("language")
    allow_docstrings = bool(payload.get("allow_docstrings", False))

    try:
        language, _ = detect_language(
            code=original_code,
            filename=filename if isinstance(filename, str) else None,
            explicit_language=explicit_language if isinstance(explicit_language, str) else None,
        )
        result = OutputValidator().validate(
            original_code=original_code,
            generated_code=generated_code,
            language=language,
            allow_docstrings=allow_docstrings,
        )
    except UnsupportedLanguageError as exc:
        return jsonify({"error": str(exc)}), 400
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(result.to_dict()), 200
