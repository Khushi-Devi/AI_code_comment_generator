"""Normalized structural, analysis, AI, and validation schemas."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class SyntaxErrorInfo:
    line: int
    column: int
    message: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class FunctionInfo:
    name: str
    start_line: int
    end_line: int
    parameters: list[str] = field(default_factory=list)
    return_count: int = 0
    is_method: bool = False
    class_name: str | None = None
    is_recursive: bool = False
    cyclomatic_complexity: int = 1
    max_nesting_depth: int = 0
    loop_count: int = 0
    branch_count: int = 0
    line_count: int = 1
    has_docstring: bool = False
    calls: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ClassInfo:
    name: str
    start_line: int
    end_line: int
    methods: list[str] = field(default_factory=list)
    base_classes: list[str] = field(default_factory=list)
    has_docstring: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class LoopInfo:
    kind: str
    start_line: int
    end_line: int
    nesting_depth: int
    condition: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class BranchInfo:
    kind: str
    start_line: int
    end_line: int
    nesting_depth: int
    condition: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ReturnInfo:
    line: int
    expression: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AlgorithmicSignal:
    kind: str
    line: int
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ExistingComment:
    line: int
    text: str
    kind: str = "inline"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ParsedUnit:
    language: str
    syntax_valid: bool
    syntax_errors: list[SyntaxErrorInfo] = field(default_factory=list)
    functions: list[FunctionInfo] = field(default_factory=list)
    classes: list[ClassInfo] = field(default_factory=list)
    loops: list[LoopInfo] = field(default_factory=list)
    branches: list[BranchInfo] = field(default_factory=list)
    returns: list[ReturnInfo] = field(default_factory=list)
    algorithmic_signals: list[AlgorithmicSignal] = field(default_factory=list)
    existing_comments: list[ExistingComment] = field(default_factory=list)
    max_nesting_depth: int = 0
    total_lines: int = 0
    code_lines: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CommentTarget:
    line_number: int
    end_line: int
    target_type: str
    name: str
    priority: str
    score: float
    reasons: list[str] = field(default_factory=list)
    snippet: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ComplexityMetrics:
    cyclomatic_complexity: int
    max_nesting_depth: int
    total_lines: int
    code_lines: int
    function_count: int
    class_count: int
    loop_count: int
    branch_count: int
    return_count: int
    per_function_complexity: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AnalysisResult:
    language: str
    detection_source: str
    syntax_valid: bool
    syntax_errors: list[SyntaxErrorInfo]
    functions: list[FunctionInfo]
    classes: list[ClassInfo]
    loops: list[LoopInfo]
    branches: list[BranchInfo]
    returns: list[ReturnInfo]
    algorithmic_signals: list[AlgorithmicSignal]
    complexity: ComplexityMetrics
    comment_targets: list[CommentTarget]
    overall_comment_priority: str
    overall_comment_score: float
    summary: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CommentSuggestion:
    line: int
    target_name: str
    comment_type: str  # "inline" | "docstring"
    text: str
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ValidationCheck:
    name: str
    passed: bool
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ValidationResult:
    valid: bool
    syntax_valid: bool
    integrity_valid: bool
    language: str
    checks: list[ValidationCheck] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    notes: str = (
        "Structural AST/CST and normalized executable token-stream checks provide strong "
        "protection against unintended code modifications, without claiming formal "
        "mathematical proof of identical runtime semantics."
    )
    original_token_count: int = 0
    generated_token_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
