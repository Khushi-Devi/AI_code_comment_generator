"""High-level AST/CST analysis coordinator."""

from __future__ import annotations

from backend.analyzers.comment_need_analyzer import CommentNeedAnalyzer
from backend.analyzers.complexity_analyzer import ComplexityAnalyzer
from backend.models.schemas import AnalysisResult
from backend.parsers.detect import detect_language
from backend.parsers.parser_factory import get_parser


class ASTAnalyzer:
    """Runs language detection, AST/CST parsing, complexity analysis, and comment-need scoring."""

    def __init__(self) -> None:
        self._complexity_analyzer = ComplexityAnalyzer()
        self._comment_need_analyzer = CommentNeedAnalyzer()

    def analyze(
        self,
        code: str,
        filename: str | None = None,
        explicit_language: str | None = None,
    ) -> AnalysisResult:
        if not isinstance(code, str) or not code.strip():
            raise ValueError("Source code cannot be empty.")

        language, detection_source = detect_language(
            code=code,
            filename=filename,
            explicit_language=explicit_language,
        )
        parser = get_parser(language)
        unit = parser.parse(code)
        complexity = self._complexity_analyzer.analyze(unit)
        targets, overall_priority, overall_score = self._comment_need_analyzer.analyze(
            code=code,
            unit=unit,
            complexity=complexity,
        )

        if not unit.syntax_valid:
            summary = (
                f"Detected {language} ({detection_source}) with {len(unit.syntax_errors)} syntax error(s). "
                "Fix syntax issues before generating comments."
            )
        else:
            sig_names = sorted({s.kind.replace("_", " ") for s in unit.algorithmic_signals})
            sig_text = f"; signals: {', '.join(sig_names)}" if sig_names else ""
            summary = (
                f"Language: {language} ({detection_source}). "
                f"{complexity.function_count} function(s), {complexity.class_count} class(es), "
                f"{complexity.loop_count} loop(s), {complexity.branch_count} branch(es), "
                f"cyclomatic complexity {complexity.cyclomatic_complexity}, "
                f"max nesting depth {complexity.max_nesting_depth}"
                f"{sig_text}. Comment priority: {overall_priority} ({overall_score}/100)."
            )

        return AnalysisResult(
            language=language,
            detection_source=detection_source,
            syntax_valid=unit.syntax_valid,
            syntax_errors=unit.syntax_errors,
            functions=unit.functions,
            classes=unit.classes,
            loops=unit.loops,
            branches=unit.branches,
            returns=unit.returns,
            algorithmic_signals=unit.algorithmic_signals,
            complexity=complexity,
            comment_targets=targets,
            overall_comment_priority=overall_priority,
            overall_comment_score=overall_score,
            summary=summary,
        )
