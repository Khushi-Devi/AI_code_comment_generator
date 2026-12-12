from backend.parsers.detect import detect
from flask import Blueprint, request, jsonify
from backend.ai.comment_generator import CommentGenerator
from backend.validators.output_validator import OutputValidator
from backend.config import Config

code_bp = Blueprint("code", __name__)
comment_generator = CommentGenerator()
output_validator = OutputValidator()

@code_bp.route("/api/generate", methods=["POST"])
def generate_comments():
    data = request.get_json() or {}
    code = data.get("code", "")
    language = data.get("language", "auto")
    comment_style = data.get("comment_style", "detailed")

    detection = None
    if language == "auto":
        try:
            detection = detect(code)
            language = detection["language"]
        except ValueError as exc:
            return jsonify({"success": False, "error": str(exc), "parse_error": str(exc)}), 400

    if not Config.is_language_supported(language):
        return jsonify({
            "success": False,
            "error": Config.language_support_error(language),
            "commented_code": code,
            "analysis": {},
            "validation": {"is_valid": False, "error": Config.language_support_error(language)}
        }), 400

    language = Config.normalize_language(language)

    if not code:
        return jsonify({
            "success": False,
            "error": "No source code provided."
        }), 400

    if len(code.encode("utf-8")) > Config.MAX_FILE_SIZE_BYTES:
        return jsonify({
            "success": False,
            "error": "Source code exceeds maximum allowed size (1MB)."
        }), 400

    res = comment_generator.generate_comments(code, language, comment_style)
    
    res["detection"] = detection
    status_code = 200 if res.get("success") else 400
    if not res.get("success") and res.get("commented_code"):
        # Even if AI server was unreachable, return 200 with clear error message in payload
        status_code = 200

    return jsonify(res), status_code

@code_bp.route("/api/validate", methods=["POST"])
def validate_code():
    data = request.get_json() or {}
    original_code = data.get("original_code", "")
    generated_code = data.get("generated_code", "")
    language = data.get("language", "python")

    if not Config.is_language_supported(language):
        return jsonify({
            "is_valid": False,
            "syntax_valid": False,
            "integrity_valid": False,
            "error": Config.language_support_error(language)
        }), 400

    language = Config.normalize_language(language)
    val_res = output_validator.validate_and_filter(original_code, generated_code, language)
    return jsonify(val_res), 200
