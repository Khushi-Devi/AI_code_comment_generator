"""Tests for multi-language parsing, AST extraction, complexity, and comment-need scoring."""

import pytest

from backend.analyzers.ast_analyzer import ASTAnalyzer
from backend.parsers.detect import UnsupportedLanguageError, detect_language
from backend.parsers.parser_factory import get_parser
from tests.conftest import (
    BACKTRACKING_PY,
    BINARY_SEARCH_PY,
    BIT_MANIPULATION_PY,
    CPP_FUNCTIONS,
    C_FUNCTIONS,
    DP_PY,
    JAVA_CLASS,
    JS_FUNCTIONS,
    OOP_PYTHON,
    RECURSIVE_FACTORIAL_PY,
    TREE_TRAVERSAL_PY,
)


def test_python_binary_search_analysis():
    analyzer = ASTAnalyzer()
    res = analyzer.analyze(BINARY_SEARCH_PY, filename="search.py")
    assert res.language == "python"
    assert res.detection_source == "extension"
    assert res.syntax_valid is True
    assert res.complexity.function_count == 1
    assert res.complexity.loop_count == 1
    assert res.complexity.branch_count >= 2
    assert res.complexity.cyclomatic_complexity >= 4
    assert res.complexity.max_nesting_depth >= 2
    assert any(s.kind == "sorting_or_searching" for s in res.algorithmic_signals)


def test_python_recursive_factorial_and_tree_traversal():
    analyzer = ASTAnalyzer()
    fact = analyzer.analyze(RECURSIVE_FACTORIAL_PY, explicit_language="python")
    assert fact.functions[0].is_recursive is True
    assert any(s.kind == "recursion" for s in fact.algorithmic_signals)
    # Recursion boosts comment priority even when function is short
    assert fact.comment_targets[0].score >= 35.0

    tree = analyzer.analyze(TREE_TRAVERSAL_PY, explicit_language="python")
    kinds = {s.kind for s in tree.algorithmic_signals}
    assert "recursion" in kinds
    assert "tree_or_graph_pattern" in kinds


def test_python_backtracking_bit_dp_and_oop():
    analyzer = ASTAnalyzer()

    bt = analyzer.analyze(BACKTRACKING_PY, explicit_language="python")
    assert any(s.kind == "backtracking" for s in bt.algorithmic_signals)

    bits = analyzer.analyze(BIT_MANIPULATION_PY, explicit_language="python")
    assert any(s.kind == "bit_manipulation" for s in bits.algorithmic_signals)

    dp = analyzer.analyze(DP_PY, explicit_language="python")
    assert any(s.kind == "dynamic_programming" for s in dp.algorithmic_signals)

    oop = analyzer.analyze(OOP_PYTHON, explicit_language="python")
    assert oop.complexity.class_count == 1
    assert oop.classes[0].name == "LRUCache"
    assert set(oop.classes[0].methods) == {"__init__", "get", "put"}
    assert oop.complexity.function_count == 3


def test_java_parsing_and_analysis():
    analyzer = ASTAnalyzer()
    res = analyzer.analyze(JAVA_CLASS, filename="BinaryTree.java")
    assert res.language == "java"
    assert res.syntax_valid is True
    assert len(res.classes) >= 1
    fn_names = {f.name for f in res.functions}
    assert "maxDepth" in fn_names
    max_depth_fn = next(f for f in res.functions if f.name == "maxDepth")
    assert max_depth_fn.is_recursive is True
    assert any(s.kind == "tree_or_graph_pattern" for s in res.algorithmic_signals)


def test_c_cpp_javascript_parsing_and_analysis():
    analyzer = ASTAnalyzer()

    c_res = analyzer.analyze(C_FUNCTIONS, filename="algo.c")
    assert c_res.language == "c"
    assert c_res.syntax_valid is True
    assert {f.name for f in c_res.functions} >= {"is_power_of_two", "binary_search_c"}
    assert any(s.kind == "bit_manipulation" for s in c_res.algorithmic_signals)

    cpp_res = analyzer.analyze(CPP_FUNCTIONS, filename="solver.cpp")
    assert cpp_res.language == "cpp"
    assert cpp_res.syntax_valid is True
    assert any(c.name == "Solver" for c in cpp_res.classes)
    assert any(f.name == "backtrack" and f.is_recursive for f in cpp_res.functions)
    assert any(s.kind == "backtracking" for s in cpp_res.algorithmic_signals)

    js_res = analyzer.analyze(JS_FUNCTIONS, filename="knapsack.js")
    assert js_res.language == "javascript"
    assert js_res.syntax_valid is True
    assert js_res.functions[0].name == "knapsack"
    assert js_res.complexity.max_nesting_depth >= 2
    assert any(s.kind == "dynamic_programming" for s in js_res.algorithmic_signals)


def test_language_detection_and_unsupported_errors():
    lang, src = detect_language(JS_FUNCTIONS)
    assert lang == "javascript"
    assert src == "heuristic"

    with pytest.raises(UnsupportedLanguageError):
        detect_language("fn main() {}", filename="main.rs")

    with pytest.raises(UnsupportedLanguageError):
        get_parser("ruby")


def test_invalid_syntax_detected_across_languages():
    py_unit = get_parser("python").parse("def broken(:\n    pass")
    assert py_unit.syntax_valid is False
    assert len(py_unit.syntax_errors) >= 1

    java_unit = get_parser("java").parse("public class Bad { int x = ; }")
    assert java_unit.syntax_valid is False

    c_unit = get_parser("c").parse("int f( { return ; }")
    assert c_unit.syntax_valid is False
