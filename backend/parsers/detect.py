"""Language detection by explicit selection, filename extension, or content heuristics."""

from __future__ import annotations

import re
from pathlib import Path

from backend.config import EXTENSION_TO_LANGUAGE, SUPPORTED_LANGUAGES


class UnsupportedLanguageError(ValueError):
    """Raised when a requested or detected language is not supported."""


_ALIASES = {
    "py": "python",
    "python": "python",
    "java": "java",
    "c": "c",
    "cpp": "cpp",
    "c++": "cpp",
    "cc": "cpp",
    "cxx": "cpp",
    "js": "javascript",
    "javascript": "javascript",
    "ecmascript": "javascript",
}


def normalize_language(language: str | None) -> str | None:
    """Normalize user-provided language identifiers to canonical names."""
    if language is None:
        return None
    cleaned = language.strip().lower()
    if not cleaned or cleaned == "auto":
        return None
    if cleaned in _ALIASES:
        return _ALIASES[cleaned]
    raise UnsupportedLanguageError(
        f"Unsupported language '{language}'. Supported languages: {', '.join(SUPPORTED_LANGUAGES)}."
    )


def detect_from_extension(filename: str | None) -> str | None:
    """Detect language from file extension; raise if filename has an unknown code extension."""
    if not filename:
        return None
    suffix = Path(filename.strip()).suffix.lower()
    if not suffix:
        return None
    if suffix in EXTENSION_TO_LANGUAGE:
        return EXTENSION_TO_LANGUAGE[suffix]
    raise UnsupportedLanguageError(
        f"Unsupported file extension '{suffix}'. Supported extensions: {', '.join(sorted(EXTENSION_TO_LANGUAGE))}."
    )


def detect_from_code(code: str) -> str:
    """Heuristically infer one of the five supported languages from source text."""
    stripped = code.strip()
    if not stripped:
        return "python"

    # Strong Java indicators
    if re.search(r"\bpublic\s+(?:class|interface|enum|record)\b", code) or re.search(
        r"\bSystem\.out\.print", code
    ) or re.search(r"\bimport\s+java\.", code):
        return "java"

    # Strong C++ indicators
    if (
        re.search(r"#include\s*<(?:iostream|vector|string|algorithm|map|unordered_map|queue|stack|memory)>", code)
        or re.search(r"\bstd::", code)
        or re.search(r"\busing\s+namespace\s+std\b", code)
        or re.search(r"\btemplate\s*<", code)
        or re.search(r"\bclass\s+\w+\s*(?::\s*(?:public|private|protected)\s+\w+)?\s*\{", code)
    ):
        return "cpp"

    # Strong C indicators
    if (
        re.search(r"#include\s*<(?:stdio\.h|stdlib\.h|string\.h|stdint\.h|stdbool\.h|math\.h)>", code)
        or re.search(r"\bprintf\s*\(", code)
        or re.search(r"\bmalloc\s*\(", code)
        or re.search(r"\bstruct\s+\w+\s*\{", code)
    ):
        return "c"

    # Strong JavaScript indicators
    if (
        re.search(r"\b(?:const|let|var)\s+\w+\s*=", code)
        or re.search(r"=>", code)
        or re.search(r"\bfunction\s+\w*\s*\(", code)
        or re.search(r"\bconsole\.log\s*\(", code)
        or re.search(r"\bexport\s+(?:default|function|const|class)\b", code)
    ):
        return "javascript"

    # Strong Python indicators
    if (
        re.search(r"^\s*(?:def|class|async\s+def)\s+\w+\s*[\(:]", code, re.MULTILINE)
        or re.search(r"^\s*(?:from\s+\w+\s+import|import\s+\w+)", code, re.MULTILINE)
        or re.search(r"\belif\b", code)
    ):
        return "python"

    # Fallback brace-based check for C-family vs Python
    if "{" in code and "}" in code and ";" in code:
        if re.search(r"\b(?:int|void|char|double|float|size_t)\s+\w+\s*\(", code):
            return "c"
        return "javascript"

    return "python"


def detect_language(
    code: str,
    filename: str | None = None,
    explicit_language: str | None = None,
) -> tuple[str, str]:
    """Resolve canonical language and detection source ('manual', 'extension', or 'heuristic')."""
    normalized = normalize_language(explicit_language)
    if normalized is not None:
        return normalized, "manual"

    by_ext = detect_from_extension(filename)
    if by_ext is not None:
        return by_ext, "extension"

    return detect_from_code(code), "heuristic"
