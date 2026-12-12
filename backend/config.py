import os

class Config:
    OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    MODEL_NAME = os.environ.get("MODEL_NAME", "qwen2.5-coder:3b")
    MAX_FILE_SIZE_BYTES = 1 * 1024 * 1024  # 1MB max file upload size
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-ai-comment-generator")
    
    # Supported languages status
    SUPPORTED_LANGUAGES = {
        "python": {"name": "Python", "status": "active", "parser": "ast"},
        "javascript": {"name": "JavaScript", "status": "active", "parser": "treesitter"},
        "java": {"name": "Java", "status": "active", "parser": "treesitter"},
        "c": {"name": "C", "status": "active", "parser": "treesitter"},
        "cpp": {"name": "C++", "status": "active", "parser": "treesitter"}
    }
    
    # Complexity thresholds
    COMPLEXITY_THRESHOLDS = {
        "LOW": (1, 5),
        "MEDIUM": (6, 10),
        "HIGH": (11, float("inf"))
    }


    @classmethod
    def normalize_language(cls, language):
        """Return a canonical language key for API and parser use."""
        value = str(language or "python").strip().lower()
        aliases = {"py": "python", "js": "javascript", "c++": "cpp"}
        return aliases.get(value, value)

    @classmethod
    def is_language_supported(cls, language):
        """Only languages with a real parser marked active may be processed."""
        key = cls.normalize_language(language)
        return cls.SUPPORTED_LANGUAGES.get(key, {}).get("status") == "active"

    @classmethod
    def language_support_error(cls, language):
        key = cls.normalize_language(language)
        details = cls.SUPPORTED_LANGUAGES.get(key)
        if details and details.get("status") != "active":
            label = details.get("name", key)
            return (
                f"{label} support is not available yet. "
                "Supported: Python, Java, C, C++ and JavaScript."
            )
        if not details:
            return (
                f"Unsupported language '{language}'. "
                "Supported: Python, Java, C, C++ and JavaScript."
            )
        return None
