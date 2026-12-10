"""Rule-based comment redundancy filter preserving intent and algorithmic explanations."""

from __future__ import annotations

import re

from backend.models.schemas import CommentSuggestion

# Semantic / intent terms that indicate a comment provides genuine value
# even when concise.
_VALUABLE_INTENT_KEYWORDS = (
    "because",
    "why",
    "avoid",
    "prevent",
    "ensure",
    "guarantee",
    "invariant",
    "edge case",
    "base case",
    "corner case",
    "terminat",
    "converg",
    "overflow",
    "underflow",
    "bound",
    "guard",
    "sentinel",
    "recurs",
    "backtrack",
    "prune",
    "memo",
    "cache",
    "tabulat",
    "dynamic programming",
    "divide",
    "conquer",
    "midpoint",
    "pivot",
    "partition",
    "binary search",
    "bitmask",
    "mask",
    "parity",
    "shift",
    "toggle",
    "clear",
    "isolate",
    "traverse",
    "visited",
    "cycle",
    "depth",
    "breadth",
    "shortest",
    "balance",
    "transform",
    "normalize",
    "fallback",
    "short-circuit",
    "complexity",
    "o(",
    "time ",
    "space ",
    "tradeoff",
    "assume",
    "require",
    "validate",
    "preserve",
    "rollback",
    "undo",
    "swap",
    "in-place",
)

# Explicit syntax-restating patterns
_OBVIOUS_RESTATEMENT_PATTERNS = (
    re.compile(r"^(?:increment|decrement|increase|decrease)\s+[a-z_]\w*(?:\s+by\s+1)?\.?$", re.I),
    re.compile(r"^(?:initialize|init|set|declare|define|create|assign)\s+[a-z_]\w*(?:\s+to\s+[\w\.\-\'\"]+)?\.?$", re.I),
    re.compile(r"^(?:return|returns)\s+(?:the\s+)?(?:result|value|output|answer|[a-z_]\w*)\.?$", re.I),
    re.compile(r"^(?:loop|iterate)\s+(?:over|through)\s+(?:the\s+)?[a-z_]\w*\.?$", re.I),
    re.compile(r"^(?:check|test)\s+if\s+.{1,40}$", re.I),
    re.compile(r"^(?:end\s+of|start\s+of)\s+(?:loop|function|class|if|method|file)\.?$", re.I),
    re.compile(r"^(?:import|include)\s+[a-z_][\w\./]*\.?$", re.I),
    re.compile(r"^(?:print|log|output)\s+(?:the\s+)?[a-z_]\w*\.?$", re.I),
    re.compile(r"^(?:add|append|push)\s+[a-z_]\w*\s+(?:to|into)\s+[a-z_]\w*\.?$", re.I),
    re.compile(r"^(?:call|invoke)\s+(?:the\s+)?(?:function|method)?\s*[a-z_]\w*\.?$", re.I),
)

_STOPWORDS = {
    "the", "a", "an", "to", "of", "in", "on", "for", "and", "or", "is", "are",
    "this", "that", "with", "by", "from", "as", "into", "if", "else", "then",
    "var", "let", "const", "int", "void", "def", "return", "function", "class",
}


def _strip_comment_markers(text: str) -> str:
    cleaned = text.strip()
    cleaned = re.sub(r"^/\*+\s*|\s*\*+/$", "", cleaned)
    cleaned = re.sub(r"^(?:#+|//+|\*+)\s*", "", cleaned, flags=re.MULTILINE)
    cleaned = cleaned.strip().strip('"\'').strip()
    return " ".join(cleaned.split())


def _has_valuable_intent(normalized_lower: str) -> bool:
    return any(kw in normalized_lower for kw in _VALUABLE_INTENT_KEYWORDS)


def _extract_word_tokens(text: str) -> set[str]:
    return {
        w for w in re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", text.lower())
        if w not in _STOPWORDS and len(w) > 1
    }


def is_redundant_comment(comment_text: str, target_code_line: str = "", comment_type: str = "inline") -> tuple[bool, str]:
    """Return (True, reason) if comment merely restates obvious syntax, else (False, '')."""
    cleaned = _strip_comment_markers(comment_text)
    if not cleaned:
        return True, "Empty comment text"

    lowered = cleaned.lower()

    # Never delete docstrings unless empty
    if comment_type == "docstring":
        if len(cleaned) < 5:
            return True, "Docstring is too trivial"
        return False, ""

    # Preserve useful explanations of intent, edge cases, recursion, termination, invariants, etc.
    if _has_valuable_intent(lowered):
        return False, ""

    for pattern in _OBVIOUS_RESTATEMENT_PATTERNS:
        if pattern.match(cleaned):
            return True, f"Restates obvious syntax ('{cleaned}')"

    # Token-overlap check against the target line: if nearly all content words
    # simply echo identifiers/keywords on the code line without adding rationale.
    if target_code_line.strip():
        comment_words = _extract_word_tokens(cleaned)
        code_words = _extract_word_tokens(target_code_line)
        if comment_words and len(comment_words) <= 6:
            novel_words = comment_words - code_words
            if len(novel_words) == 0:
                return True, "Comment words only echo identifiers from the code line"

    return False, ""


class RedundancyDetector:
    """Filters out redundant syntax-restating comments while keeping meaningful explanations."""

    def filter_suggestions(
        self,
        suggestions: list[CommentSuggestion],
        source_code: str,
    ) -> tuple[list[CommentSuggestion], list[dict]]:
        lines = source_code.splitlines()
        kept: list[CommentSuggestion] = []
        rejected: list[dict] = []

        for suggestion in suggestions:
            line_idx = suggestion.line - 1
            target_line = lines[line_idx] if 0 <= line_idx < len(lines) else ""
            redundant, reason = is_redundant_comment(
                suggestion.text,
                target_code_line=target_line,
                comment_type=suggestion.comment_type,
            )
            if redundant:
                rejected.append(
                    {
                        "line": suggestion.line,
                        "text": suggestion.text,
                        "reason": reason,
                    }
                )
            else:
                kept.append(suggestion)

        return kept, rejected
