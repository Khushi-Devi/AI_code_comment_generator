from backend.parsers.detect import detect
from flask import Blueprint, request, jsonify
from backend.analyzers.ast_analyzer import ASTAnalyzer
from backend.config import Config

analysis_bp = Blueprint("analysis", __name__)
ast_analyzer = ASTAnalyzer()

@analysis_bp.route("/api/languages", methods=["GET"])
def get_languages():
    return jsonify({
        "success": True,
        "languages": Config.SUPPORTED_LANGUAGES
    }), 200

@analysis_bp.route("/api/analyze", methods=["POST"])
def analyze_code():
    data = request.get_json() or {}
    code = data.get("code", "")
    language = data.get("language", "auto")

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
            "language": language,
            "parse_error": Config.language_support_error(language),
            "error": Config.language_support_error(language)
        }), 400

    language = Config.normalize_language(language)

    if not code:
        return jsonify({
            "success": False,
            "error": "No source code provided for analysis."
        }), 400

    if len(code.encode("utf-8")) > Config.MAX_FILE_SIZE_BYTES:
        return jsonify({
            "success": False,
            "error": "Source code exceeds 1MB limit."
        }), 400

    result = ast_analyzer.analyze_code(code, language)
    result["detection"] = detection
    return jsonify(result), 200 if result.get("success") else 400
