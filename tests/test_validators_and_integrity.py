"""Tests for syntax validation and executable code-integrity validation."""

from backend.validators.output_validator import OutputValidator
from tests.conftest import (
    BINARY_SEARCH_PY,
    CPP_FUNCTIONS,
    C_FUNCTIONS,
    JAVA_CLASS,
    JS_FUNCTIONS,
)


def test_python_integrity_passes_for_inline_comments():
    commented = (
        "def binary_search(nums, target):\n"
        "    left = 0\n"
        "    right = len(nums) - 1\n"
        "    # Narrow the search interval until bounds cross\n"
        "    while left <= right:\n"
        "        # Compute midpoint without integer overflow risk\n"
        "        mid = left + (right - left) // 2\n"
        "        if nums[mid] == target:\n"
        "            return mid\n"
        "        elif nums[mid] < target:\n"
        "            left = mid + 1\n"
        "        else:\n"
        "            right = mid - 1\n"
        "    return -1\n"
    )
    res = OutputValidator().validate(BINARY_SEARCH_PY, commented, "python", allow_docstrings=False)
    assert res.valid is True
    assert res.syntax_valid is True
    assert res.integrity_valid is True
    assert res.original_token_count == res.generated_token_count


def test_python_docstring_handled_separately():
    with_doc = (
        "def binary_search(nums, target):\n"
        '    """Locate target in a sorted list using binary search."""\n'
        "    left = 0\n"
        "    right = len(nums) - 1\n"
        "    while left <= right:\n"
        "        mid = left + (right - left) // 2\n"
        "        if nums[mid] == target:\n"
        "            return mid\n"
        "        elif nums[mid] < target:\n"
        "            left = mid + 1\n"
        "        else:\n"
        "            right = mid - 1\n"
        "    return -1\n"
    )
    # Disallowed when allow_docstrings=False because docstrings alter __doc__ metadata
    rejected = OutputValidator().validate(BINARY_SEARCH_PY, with_doc, "python", allow_docstrings=False)
    assert rejected.valid is False
    assert rejected.integrity_valid is False

    # Allowed when allow_docstrings=True
    accepted = OutputValidator().validate(BINARY_SEARCH_PY, with_doc, "python", allow_docstrings=True)
    assert accepted.valid is True
    assert len(accepted.warnings) >= 1


def test_python_integrity_rejects_executable_code_tampering():
    tampered = BINARY_SEARCH_PY.replace("left <= right", "left < right")
    res = OutputValidator().validate(BINARY_SEARCH_PY, tampered, "python")
    assert res.valid is False
    assert res.integrity_valid is False


def test_java_c_cpp_js_integrity_pass_and_tamper_rejection():
    cases = [
        ("java", JAVA_CLASS, "// Recursive depth computation\n" + JAVA_CLASS, JAVA_CLASS.replace("return 0;", "return 1;")),
        ("c", C_FUNCTIONS, "// Bitmask power-of-two test\n" + C_FUNCTIONS, C_FUNCTIONS.replace("n - 1", "n + 1")),
        ("cpp", CPP_FUNCTIONS, "// Backtracking subset solver\n" + CPP_FUNCTIONS, CPP_FUNCTIONS.replace("i + 1", "i + 2")),
        ("javascript", JS_FUNCTIONS, "// 1D DP capacity sweep\n" + JS_FUNCTIONS, JS_FUNCTIONS.replace("capacity + 1", "capacity + 2")),
    ]
    validator = OutputValidator()
    for lang, orig, commented, tampered in cases:
        ok = validator.validate(orig, commented, lang)
        assert ok.valid is True, f"{lang} commented failed: {ok.errors}"
        bad = validator.validate(orig, tampered, lang)
        assert bad.valid is False, f"{lang} tampered code should fail integrity"
