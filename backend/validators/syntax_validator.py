"""Language-specific syntax validation."""

from __future__ import annotations

from backend.models.schemas import SyntaxErrorInfo
from backend.parsers.parser_factory import get_parser


class SyntaxValidator:
    """Validates source syntax using Python AST or Tree-sitter grammars."""

    def validate(self, code: str, language: str) -> tuple[bool, list[SyntaxErrorInfo]]:
        if not isinstance(code, str) or not code.strip():
            return False, [SyntaxErrorInfo(line=1, column=1, message="Source code is empty.")]
        parser = get_parser(language)
        unit = parser.parse(code)
        return unit.syntax_valid, unit.syntax_errors
