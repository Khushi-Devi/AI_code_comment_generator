"""Flask application factory for JOVAC Studio."""

from __future__ import annotations

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from backend.config import settings
from backend.routes.analysis_routes import analysis_bp
from backend.routes.code_routes import code_bp
from backend.routes.health_routes import health_bp


def create_app() -> Flask:
    """Create and configure the Flask application."""
    static_dir = str(settings.frontend_dir)
    app = Flask(__name__, static_folder=static_dir, static_url_path="")
    app.config["JSON_SORT_KEYS"] = False
    CORS(app)

    app.register_blueprint(health_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(code_bp)

    @app.get("/")
    def index():
        return send_from_directory(static_dir, "index.html")

    @app.errorhandler(404)
    def handle_404(err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "API endpoint not found."}), 404
        return send_from_directory(static_dir, "index.html")

    @app.errorhandler(405)
    def handle_405(err):
        return jsonify({"error": "HTTP method not allowed."}), 405

    @app.errorhandler(500)
    def handle_500(err):
        return jsonify({"error": "Internal server error."}), 500

    return app
