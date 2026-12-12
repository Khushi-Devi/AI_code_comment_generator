import os
from flask import Flask, send_from_directory
from flask_cors import CORS
from backend.config import Config
from backend.routes.health_routes import health_bp
from backend.routes.analysis_routes import analysis_bp
from backend.routes.code_routes import code_bp

def create_app():
    frontend_folder = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
    app = Flask(__name__, static_folder=frontend_folder, static_url_path="")
    app.config.from_object(Config)

    CORS(app)

    # Register blueprints
    app.register_blueprint(health_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(code_bp)

    # Serve static frontend single-page application
    @app.route("/")
    def index():
        return send_from_directory(frontend_folder, "index.html")

    @app.route("/<path:path>")
    def static_proxy(path):
        if os.path.exists(os.path.join(frontend_folder, path)):
            return send_from_directory(frontend_folder, path)
        return send_from_directory(frontend_folder, "index.html")

    return app
