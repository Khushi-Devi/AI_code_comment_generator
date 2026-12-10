"""Factory returning the appropriate parser for each supported language."""

from __future__ import annotations

from functools import lru_cache

from backend.parsers.detect import UnsupportedLanguageError, normalize_language
from backend.parsers.python_parser import PythonParser
from backend.parsers.treesitter_parser import TreeSitterParser


@lru_cache(maxsize=8)
def get_parser(language: str) -> PythonParser | TreeSitterParser:
    """Return a cached parser instance for the canonical language name."""
    canonical = normalize_language(language)
    if canonical is None:
        raise UnsupportedLanguageError("A language must be specified.")
    if canonical == "python":
        return PythonParser()
    if canonical in ("java", "c", "cpp", "javascript"):
        return TreeSitterParser(canonical)
    raise UnsupportedLanguageError(f"Unsupported language '{language}'.")
