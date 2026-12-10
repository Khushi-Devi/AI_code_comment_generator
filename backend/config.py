"""Centralized configuration for JOVAC Studio."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


SUPPORTED_LANGUAGES = ("python", "java", "c", "cpp", "javascript")
SUPPORTED_COMMENT_STYLES = ("short", "detailed", "beginner", "docstring")

EXTENSION_TO_LANGUAGE = {
    ".py": "python",
    ".pyw": "python",
    ".java": "java",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".hpp": "cpp",
    ".hxx": "cpp",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
}

LANGUAGE_EXTENSIONS = {
    "python": ".py",
    "java": ".java",
    "c": ".c",
    "cpp": ".cpp",
    "javascript": ".js",
}


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables with safe defaults."""

    flask_host: str = os.getenv("FLASK_HOST", "127.0.0.1")
    flask_port: int = int(os.getenv("FLASK_PORT", "5000"))
    flask_debug: bool = os.getenv("FLASK_DEBUG", "false").lower() == "true"

    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:3b")
    ollama_timeout_seconds: int = int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "120"))
    ollama_health_timeout_seconds: int = int(os.getenv("OLLAMA_HEALTH_TIMEOUT_SECONDS", "5"))

    max_code_chars: int = int(os.getenv("MAX_CODE_CHARS", "100000"))
    frontend_dir: Path = BASE_DIR / "frontend"


settings = Settings()
