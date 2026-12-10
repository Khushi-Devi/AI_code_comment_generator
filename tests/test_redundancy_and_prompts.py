"""Tests for rule-based redundancy filtering and AST-guided prompt construction."""

from backend.ai.prompt_builder import PromptBuilder
from backend.analyzers.ast_analyzer import ASTAnalyzer
from backend.analyzers.redundancy_detector import RedundancyDetector, is_redundant_comment
from backend.models.schemas import CommentSuggestion
from tests.conftest import BINARY_SEARCH_PY, RECURSIVE_FACTORIAL_PY


def test_redundancy_filter_removes_obvious_syntax_restatements():
    detector = RedundancyDetector()
    code = "i += 1\nreturn result\nfor item in items:\n    pass\n"
    suggestions = [
        CommentSuggestion(line=1, target_name="i", comment_type="inline", text="Increment i"),
        CommentSuggestion(line=2, target_name="result", comment_type="inline", text="Return result"),
        CommentSuggestion(line=3, target_name="items", comment_type="inline", text="Loop over items"),
    ]
    kept, rejected = detector.filter_suggestions(suggestions, code)
    assert len(kept) == 0
    assert len(rejected) == 3


def test_redundancy_filter_preserves_intent_edge_cases_even_when_short():
    # Short but meaningful intent/algorithmic comments must NOT be removed
    useful_comments = [
        ("Base case terminates recursion", "if n <= 1:"),
        ("Avoid integer overflow", "mid = left + (right - left) // 2"),
        ("Clear lowest set bit", "n &= (n - 1)"),
        ("Backtrack state invariant", "path.pop()"),
        ("Guard against empty tree", "if node is None:"),
    ]
    for text, code_line in useful_comments:
        redundant, _ = is_redundant_comment(text, target_code_line=code_line)
        assert redundant is False, f"Useful comment was wrongly filtered: {text}"


def test_prompt_builder_includes_structural_context_and_style():
    analysis = ASTAnalyzer().analyze(BINARY_SEARCH_PY, filename="binary_search.py")
    builder = PromptBuilder()

    sys_prompt, user_prompt = builder.build(BINARY_SEARCH_PY, analysis, style="beginner")
    assert "BEGINNER-FRIENDLY" in sys_prompt
    assert "binary_search" in user_prompt
    assert "sorting_or_searching" in user_prompt
    assert "1: def binary_search" in user_prompt

    doc_sys, _ = builder.build(RECURSIVE_FACTORIAL_PY, analysis, style="docstring")
    assert "DOCSTRING" in doc_sys
