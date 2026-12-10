"""Executable code-integrity validator for Python, Java, C, C++, and JavaScript."""

from __future__ import annotations

import ast
import io
import tokenize
from dataclasses import dataclass

from backend.models.schemas import ValidationCheck
from backend.parsers.detect import normalize_language
from backend.parsers.treesitter_parser import _COMMENT_TYPES
from backend.parsers.parser_factory import get_parser

_IGNORED_PYTHON_TOKENS = {
    tokenize.COMMENT,
    tokenize.NL,
    tokenize.NEWLINE,
    tokenize.ENCODING,
    tokenize.ENDMARKER,
    tokenize.INDENT,
    tokenize.DEDENT,
}


@dataclass
class IntegrityOutcome:
    valid: bool
    checks: list[ValidationCheck]
    errors: list[str]
    warnings: list[str]
    original_token_count: int
    generated_token_count: int


def _strip_python_docstrings_from_ast(
    tree: ast.AST,
    excluded_positions: set[tuple[int, int]],
) -> ast.AST:
    """Remove only approved docstring Expr(Constant(str)) nodes for AST comparison."""
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.body:
                first = node.body[0]
                if (
                    isinstance(first, ast.Expr)
                    and isinstance(first.value, ast.Constant)
                    and isinstance(first.value.value, str)
                ):
                    pos = (first.lineno, first.col_offset)
                    if pos in excluded_positions:
                        node.body = node.body[1:]
    return tree


def _collect_python_docstring_positions(tree: ast.AST) -> dict[tuple[str, str, int], tuple[int, int]]:
    """Map container identity -> (lineno, col_offset) of its existing docstring, if any."""
    positions: dict[tuple[str, str, int], tuple[int, int]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Module):
            key = ("module", "<module>", 0)
        elif isinstance(node, ast.ClassDef):
            key = ("class", node.name, len(node.body))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            key = ("func", node.name, len(node.body))
        else:
            continue

        if node.body:
            first = node.body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                positions[key] = (first.lineno, first.col_offset)
    return positions


def _find_added_python_docstring_positions(orig_tree: ast.AST, gen_tree: ast.AST) -> set[tuple[int, int]]:
    """Identify positions of docstrings present in gen_tree that were newly added to orig_tree."""
    added: set[tuple[int, int]] = set()

    def walk_pair(orig_node: ast.AST, gen_node: ast.AST) -> None:
        if isinstance(orig_node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and type(orig_node) is type(gen_node):
            orig_has_doc = (
                bool(orig_node.body)
                and isinstance(orig_node.body[0], ast.Expr)
                and isinstance(orig_node.body[0].value, ast.Constant)
                and isinstance(orig_node.body[0].value.value, str)
            )
            gen_has_doc = (
                bool(gen_node.body)
                and isinstance(gen_node.body[0], ast.Expr)
                and isinstance(gen_node.body[0].value, ast.Constant)
                and isinstance(gen_node.body[0].value.value, str)
            )
            if not orig_has_doc and gen_has_doc:
                first = gen_node.body[0]
                added.add((first.lineno, first.col_offset))
                gen_children_body = gen_node.body[1:]
            else:
                gen_children_body = gen_node.body

            for o_stmt, g_stmt in zip(orig_node.body, gen_children_body):
                walk_pair(o_stmt, g_stmt)
            return

        for o_child, g_child in zip(ast.iter_child_nodes(orig_node), ast.iter_child_nodes(gen_node)):
            walk_pair(o_child, g_child)

    walk_pair(orig_tree, gen_tree)
    return added


def _tokenize_python(code: str, excluded_string_positions: set[tuple[int, int]] | None = None) -> list[tuple[int, str]]:
    excluded = excluded_string_positions or set()
    tokens: list[tuple[int, str]] = []
    for tok in tokenize.generate_tokens(io.StringIO(code).readline):
        if tok.type in _IGNORED_PYTHON_TOKENS:
            continue
        if tok.type == tokenize.STRING and tok.start in excluded:
            continue
        tokens.append((tok.type, tok.string))
    return tokens


def _treesitter_executable_tokens(code: str, language: str) -> tuple[bool, list[tuple[str, str]]]:
    parser = get_parser(language)
    source_bytes = code.encode("utf-8")
    tree = parser._parser.parse(source_bytes)  # noqa: SLF001
    if tree.root_node.has_error:
        return False, []

    tokens: list[tuple[str, str]] = []

    def walk(node) -> None:
        if node.type in _COMMENT_TYPES:
            return
        if node.child_count == 0:
            text = source_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="replace").strip()
            if text:
                tokens.append((node.type, text))
            return
        for ch in node.children:
            walk(ch)

    walk(tree.root_node)
    return True, tokens


class IntegrityValidator:
    """Verifies that generated output preserves original executable code."""

    def validate(
        self,
        original_code: str,
        generated_code: str,
        language: str,
        allow_docstrings: bool = False,
    ) -> IntegrityOutcome:
        canonical = normalize_language(language)
        if canonical == "python":
            return self._validate_python(original_code, generated_code, allow_docstrings=allow_docstrings)
        return self._validate_treesitter(original_code, generated_code, canonical or language)

    def _validate_python(
        self,
        original_code: str,
        generated_code: str,
        allow_docstrings: bool,
    ) -> IntegrityOutcome:
        checks: list[ValidationCheck] = []
        errors: list[str] = []
        warnings: list[str] = []

        try:
            orig_ast = ast.parse(original_code)
        except SyntaxError as exc:
            return IntegrityOutcome(
                valid=False,
                checks=[ValidationCheck("original_ast_parse", False, f"Original syntax error: {exc.msg}")],
                errors=[f"Original Python source has a syntax error on line {exc.lineno}: {exc.msg}"],
                warnings=[],
                original_token_count=0,
                generated_token_count=0,
            )

        try:
            gen_ast = ast.parse(generated_code)
        except SyntaxError as exc:
            return IntegrityOutcome(
                valid=False,
                checks=[ValidationCheck("generated_ast_parse", False, f"Generated syntax error: {exc.msg}")],
                errors=[f"Generated Python source has a syntax error on line {exc.lineno}: {exc.msg}"],
                warnings=[],
                original_token_count=0,
                generated_token_count=0,
            )

        checks.append(ValidationCheck("ast_parse", True, "Original and generated Python code parse cleanly with ast."))

        added_doc_positions = _find_added_python_docstring_positions(orig_ast, gen_ast)
        if added_doc_positions and not allow_docstrings:
            errors.append(
                f"Detected {len(added_doc_positions)} added docstring literal(s) while docstring mode is disabled."
            )
            checks.append(
                ValidationCheck(
                    "docstring_policy",
                    False,
                    "Docstring string literals alter __doc__ metadata and are only allowed when docstring style is selected.",
                )
            )
            excluded_positions: set[tuple[int, int]] = set()
        else:
            excluded_positions = added_doc_positions if allow_docstrings else set()
            if added_doc_positions:
                warnings.append(
                    f"Verified {len(added_doc_positions)} added docstring(s); docstrings modify __doc__ metadata but not executable logic."
                )
            checks.append(
                ValidationCheck(
                    "docstring_policy",
                    True,
                    "Docstring additions handled separately from executable statements."
                    if added_doc_positions
                    else "No docstring metadata changes detected.",
                )
            )

        # Token comparison
        try:
            orig_tokens = _tokenize_python(original_code)
            gen_tokens = _tokenize_python(generated_code, excluded_string_positions=excluded_positions)
        except (tokenize.TokenError, IndentationError) as exc:
            return IntegrityOutcome(
                valid=False,
                checks=checks + [ValidationCheck("python_tokenize", False, str(exc))],
                errors=errors + [f"Python tokenization failed: {exc}"],
                warnings=warnings,
                original_token_count=0,
                generated_token_count=0,
            )

        tokens_match = orig_tokens == gen_tokens
        if not tokens_match:
            errors.append(
                f"Executable Python token stream mismatch (original={len(orig_tokens)}, generated={len(gen_tokens)})."
            )
        checks.append(
            ValidationCheck(
                "executable_token_stream",
                tokens_match,
                f"Matched {len(orig_tokens)} executable Python tokens (excluding comments/whitespace"
                + (" and approved docstrings)." if excluded_positions else ").")
                if tokens_match
                else "Executable token stream changed between original and generated code.",
            )
        )

        # AST equivalence check
        gen_ast_stripped = _strip_python_docstrings_from_ast(ast.parse(generated_code), excluded_positions)
        ast_match = ast.dump(orig_ast) == ast.dump(gen_ast_stripped)
        if not ast_match:
            errors.append("Python AST structure differs from original source.")
        checks.append(
            ValidationCheck(
                "ast_structural_equivalence",
                ast_match,
                "AST matches original executable nodes." if ast_match else "AST structure changed.",
            )
        )

        valid = len(errors) == 0 and tokens_match and ast_match
        return IntegrityOutcome(
            valid=valid,
            checks=checks,
            errors=errors,
            warnings=warnings,
            original_token_count=len(orig_tokens),
            generated_token_count=len(gen_tokens),
        )

    def _validate_treesitter(
        self,
        original_code: str,
        generated_code: str,
        language: str,
    ) -> IntegrityOutcome:
        checks: list[ValidationCheck] = []
        errors: list[str] = []
        warnings: list[str] = []

        orig_ok, orig_tokens = _treesitter_executable_tokens(original_code, language)
        if not orig_ok:
            return IntegrityOutcome(
                valid=False,
                checks=[ValidationCheck("original_treesitter_parse", False, f"Original {language} code has parse errors.")],
                errors=[f"Original {language} source contains syntax/parse errors."],
                warnings=[],
                original_token_count=0,
                generated_token_count=0,
            )

        gen_ok, gen_tokens = _treesitter_executable_tokens(generated_code, language)
        if not gen_ok:
            return IntegrityOutcome(
                valid=False,
                checks=[ValidationCheck("generated_treesitter_parse", False, f"Generated {language} code has parse errors.")],
                errors=[f"Generated {language} source contains syntax/parse errors."],
                warnings=[],
                original_token_count=len(orig_tokens),
                generated_token_count=0,
            )

        checks.append(
            ValidationCheck(
                "treesitter_parse",
                True,
                f"Both original and generated {language} sources parse with zero Tree-sitter errors.",
            )
        )

        tokens_match = orig_tokens == gen_tokens
        if not tokens_match:
            errors.append(
                f"Executable {language} token stream mismatch (original={len(orig_tokens)}, generated={len(gen_tokens)})."
            )
        checks.append(
            ValidationCheck(
                "executable_token_stream",
                tokens_match,
                f"Matched {len(orig_tokens)} normalized {language} executable tokens (identifiers, operators, literals, statements)."
                if tokens_match
                else f"Normalized {language} executable tokens differ from original source.",
            )
        )

        return IntegrityOutcome(
            valid=tokens_match and len(errors) == 0,
            checks=checks,
            errors=errors,
            warnings=warnings,
            original_token_count=len(orig_tokens),
            generated_token_count=len(gen_tokens),
        )
