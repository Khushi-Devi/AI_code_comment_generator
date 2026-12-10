"""AST-guided, integrity-verified comment generation pipeline."""

from __future__ import annotations

import ast
import json
import re
import textwrap
from typing import Any

from backend.ai.ollama_client import OllamaClient
from backend.ai.prompt_builder import PromptBuilder
from backend.analyzers.ast_analyzer import ASTAnalyzer
from backend.analyzers.redundancy_detector import RedundancyDetector
from backend.config import SUPPORTED_COMMENT_STYLES, settings
from backend.models.schemas import AnalysisResult, CommentSuggestion, ValidationResult
from backend.validators.output_validator import OutputValidator


class AIResponseParseError(ValueError):
    """Raised when the AI model output cannot be parsed into valid comment suggestions."""


class IntegrityValidationError(RuntimeError):
    """Raised when generated output fails syntax or executable code-integrity validation."""

    def __init__(self, message: str, validation: ValidationResult) -> None:
        super().__init__(message)
        self.validation = validation


def _extract_json_payload(raw_text: str) -> Any:
    """Parse JSON object/array from raw model text, stripping optional markdown fences."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned, re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    start_obj = cleaned.find("{")
    end_obj = cleaned.rfind("}")
    if start_obj != -1 and end_obj > start_obj:
        try:
            return json.loads(cleaned[start_obj : end_obj + 1])
        except json.JSONDecodeError:
            pass

    start_arr = cleaned.find("[")
    end_arr = cleaned.rfind("]")
    if start_arr != -1 and end_arr > start_arr:
        try:
            return json.loads(cleaned[start_arr : end_arr + 1])
        except json.JSONDecodeError:
            pass

    raise AIResponseParseError("AI model response did not contain valid JSON comment suggestions.")


def _sanitize_comment_text(raw: str) -> str:
    """Remove accidental comment delimiters while preserving meaningful multi-line prose."""
    text = raw.strip()
    text = re.sub(r"^/\*\*?\s*|\s*\*/$", "", text)
    text = re.sub(r'^"""|\'\'\'|"""$|\'\'\'$', "", text).strip()
    lines = []
    for ln in text.splitlines():
        cleaned = re.sub(r"^(?:#+|//+|\*)\s?", "", ln.strip())
        if cleaned:
            lines.append(cleaned)
    return "\n".join(lines).strip()


def _parse_suggestions(
    raw_response: str,
    max_lines: int,
    style: str,
) -> list[CommentSuggestion]:
    payload = _extract_json_payload(raw_response)

    if isinstance(payload, dict):
        items = payload.get("comments")
        if items is None:
            raise AIResponseParseError("AI JSON response is missing the 'comments' list.")
    elif isinstance(payload, list):
        items = payload
    else:
        raise AIResponseParseError("AI JSON response must be an object with 'comments' or a list.")

    if not isinstance(items, list):
        raise AIResponseParseError("'comments' field in AI response must be a list.")

    suggestions: list[CommentSuggestion] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        raw_line = item.get("line")
        raw_text = item.get("text")
        if not isinstance(raw_text, str):
            continue
        try:
            line_num = int(raw_line)
        except (TypeError, ValueError):
            continue
        if line_num < 1 or line_num > max_lines:
            continue

        text = _sanitize_comment_text(raw_text)
        if not text:
            continue

        raw_type = str(item.get("type", "inline")).strip().lower()
        comment_type = "docstring" if (style == "docstring" and raw_type == "docstring") else "inline"
        target_name = str(item.get("target") or f"line_{line_num}").strip()
        reason = str(item.get("reason") or "").strip()

        suggestions.append(
            CommentSuggestion(
                line=line_num,
                target_name=target_name,
                comment_type=comment_type,
                text=text,
                reason=reason,
            )
        )

    return suggestions


def _wrap_comment_lines(text: str, prefix: str, indent: str, width: int = 88) -> list[str]:
    wrapped: list[str] = []
    avail = max(40, width - len(indent) - len(prefix))
    for paragraph in text.splitlines():
        for chunk in textwrap.wrap(paragraph, width=avail) or [paragraph]:
            wrapped.append(f"{indent}{prefix}{chunk}")
    return wrapped


def _format_block_doc_comment(text: str, indent: str) -> list[str]:
    safe_text = text.replace("*/", "* /")
    raw_lines = [ln.strip() for ln in safe_text.splitlines() if ln.strip()]
    if len(raw_lines) == 1:
        return [f"{indent}/** {raw_lines[0]} */"]
    out = [f"{indent}/**"]
    for ln in raw_lines:
        out.append(f"{indent} * {ln}")
    out.append(f"{indent} */")
    return out


def _find_python_docstring_insertion(
    code: str,
    target_line: int,
) -> tuple[int, str] | None:
    """Return (0-based line index to insert before, body indentation) for a Python def/class."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None

    lines = code.splitlines()
    best_node: ast.AST | None = None
    for node in ast.walk(tree):
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.lineno == target_line or (node.lineno <= target_line <= (node.end_lineno or node.lineno)):
                if best_node is None or abs(node.lineno - target_line) < abs(best_node.lineno - target_line):
                    best_node = node

    if best_node is None or not getattr(best_node, "body", None):
        return None

    # Already has a docstring -> do not duplicate or overwrite
    if ast.get_docstring(best_node) is not None:
        return None

    first_stmt = best_node.body[0]
    # Single-line def/class header (e.g. `def f(): pass`) cannot safely take an indented docstring line before `def`
    if first_stmt.lineno <= best_node.lineno:
        return None

    idx = first_stmt.lineno - 1
    if idx < 0 or idx >= len(lines):
        return None
    body_line = lines[idx]
    indent = body_line[: len(body_line) - len(body_line.lstrip(" \t"))]
    return idx, indent


def _format_python_docstring(text: str, indent: str) -> list[str]:
    safe = text.replace('"""', "'''").strip()
    doc_lines = [ln.strip() for ln in safe.splitlines() if ln.strip()]
    if len(doc_lines) == 1:
        return [f'{indent}"""{doc_lines[0]}"""']
    out = [f'{indent}"""{doc_lines[0]}']
    for ln in doc_lines[1:]:
        out.append(f"{indent}{ln}")
    out.append(f'{indent}"""')
    return out


def _insert_comments_safely(
    code: str,
    suggestions: list[CommentSuggestion],
    language: str,
) -> str:
    """Insert validated comments into original source lines without touching executable code."""
    lines = code.splitlines()
    had_trailing_newline = code.endswith("\n")
    prefix = "# " if language == "python" else "// "

    # Map 0-based line index -> list of formatted comment lines to insert BEFORE that index
    insertions: dict[int, list[str]] = {}
    used_docstring_indices: set[int] = set()
    used_inline_lines: set[int] = set()

    for suggestion in suggestions:
        idx = suggestion.line - 1
        if idx < 0 or idx >= len(lines):
            continue

        # Snap away from empty target lines if possible
        while idx < len(lines) and not lines[idx].strip():
            idx += 1
        if idx >= len(lines):
            continue

        target_line = lines[idx]
        indent = target_line[: len(target_line) - len(target_line.lstrip(" \t"))]

        if suggestion.comment_type == "docstring":
            if language == "python":
                doc_spot = _find_python_docstring_insertion(code, suggestion.line)
                if doc_spot is not None:
                    doc_idx, doc_indent = doc_spot
                    if doc_idx not in used_docstring_indices:
                        used_docstring_indices.add(doc_idx)
                        insertions.setdefault(doc_idx, []).extend(
                            _format_python_docstring(suggestion.text, doc_indent)
                        )
                    continue
                # Fallback to inline comment above header if single-line or already documented
            else:
                if idx not in used_docstring_indices:
                    used_docstring_indices.add(idx)
                    insertions.setdefault(idx, []).extend(
                        _format_block_doc_comment(suggestion.text, indent)
                    )
                continue

        # Inline comment insertion above target line
        if idx in used_inline_lines:
            continue
        # Skip if target line is already a pure comment
        stripped = target_line.strip()
        if stripped.startswith("#") or stripped.startswith("//") or stripped.startswith("/*"):
            continue
        used_inline_lines.add(idx)
        insertions.setdefault(idx, []).extend(_wrap_comment_lines(suggestion.text, prefix, indent))

    result_lines: list[str] = []
    for idx, line in enumerate(lines):
        if idx in insertions:
            result_lines.extend(insertions[idx])
        result_lines.append(line)

    output = "\n".join(result_lines)
    if had_trailing_newline:
        output += "\n"
    return output


class CommentGenerator:
    """Coordinates AST analysis, local AI comment suggestion, filtering, insertion, and validation."""

    def __init__(
        self,
        analyzer: ASTAnalyzer | None = None,
        prompt_builder: PromptBuilder | None = None,
        ollama_client: OllamaClient | None = None,
        redundancy_detector: RedundancyDetector | None = None,
        validator: OutputValidator | None = None,
    ) -> None:
        self._analyzer = analyzer or ASTAnalyzer()
        self._prompt_builder = prompt_builder or PromptBuilder()
        self._ollama_client = ollama_client or OllamaClient()
        self._redundancy_detector = redundancy_detector or RedundancyDetector()
        self._validator = validator or OutputValidator()

    def generate(
        self,
        code: str,
        filename: str | None = None,
        explicit_language: str | None = None,
        style: str = "short",
        model_override: str | None = None,
        timeout_seconds: int | None = None,
    ) -> dict[str, Any]:
        normalized_style = (style or "short").strip().lower()
        if normalized_style not in SUPPORTED_COMMENT_STYLES:
            raise ValueError(
                f"Unsupported comment style '{style}'. Supported styles: {', '.join(SUPPORTED_COMMENT_STYLES)}."
            )

        # Step 1: Analyze original source
        analysis: AnalysisResult = self._analyzer.analyze(
            code=code,
            filename=filename,
            explicit_language=explicit_language,
        )
        if not analysis.syntax_valid:
            first_err = analysis.syntax_errors[0] if analysis.syntax_errors else None
            detail = (
                f"line {first_err.line}: {first_err.message}"
                if first_err
                else "syntax error"
            )
            raise ValueError(f"Cannot generate comments for syntactically invalid {analysis.language} code ({detail}).")

        # Step 2: Build AST-guided prompt
        system_prompt, user_prompt = self._prompt_builder.build(
            code=code,
            analysis=analysis,
            style=normalized_style,
        )

        # Step 3: Query local Ollama model
        raw_response = self._ollama_client.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model_override=model_override,
            timeout_seconds=timeout_seconds,
        )

        # Step 4: Parse suggestions & run rule-based redundancy filter
        max_lines = max(1, len(code.splitlines()))
        raw_suggestions = _parse_suggestions(raw_response, max_lines=max_lines, style=normalized_style)
        kept_suggestions, rejected_suggestions = self._redundancy_detector.filter_suggestions(
            raw_suggestions,
            source_code=code,
        )

        # Step 5: Safely insert approved comments via backend logic
        commented_code = _insert_comments_safely(
            code=code,
            suggestions=kept_suggestions,
            language=analysis.language,
        )

        # Step 6 & 7: Validate resulting code & reject on failure
        validation = self._validator.validate(
            original_code=code,
            generated_code=commented_code,
            language=analysis.language,
            allow_docstrings=(normalized_style == "docstring"),
        )
        if not validation.valid:
            raise IntegrityValidationError(
                "Generated code failed code-integrity validation and was rejected.",
                validation=validation,
            )

        return {
            "language": analysis.language,
            "detection_source": analysis.detection_source,
            "style": normalized_style,
            "model": (model_override or settings.ollama_model),
            "original_code": code,
            "commented_code": commented_code,
            "suggestions_received": len(raw_suggestions),
            "suggestions_applied": len(kept_suggestions),
            "suggestions": [s.to_dict() for s in kept_suggestions],
            "rejected_redundant": rejected_suggestions,
            "analysis": analysis.to_dict(),
            "validation": validation.to_dict(),
        }
