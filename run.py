"""Application entrypoint for JOVAC Studio."""

from backend.app import create_app
from backend.config import settings

app = create_app()

if __name__ == "__main__":
    print(f"Starting JOVAC Studio at http://{settings.flask_host}:{settings.flask_port}")
    print(f"Configured local Ollama model: {settings.ollama_model} ({settings.ollama_base_url})")
    app.run(
        host=settings.flask_host,
        port=settings.flask_port,
        debug=settings.flask_debug,
    )
