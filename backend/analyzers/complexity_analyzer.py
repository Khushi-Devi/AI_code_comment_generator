"""Cyclomatic complexity and control-flow nesting analyzer."""

from __future__ import annotations

from backend.models.schemas import ComplexityMetrics, ParsedUnit


def _is_inside_any_function(line: int, unit: ParsedUnit) -> bool:
    return any(fn.start_line <= line <= fn.end_line for fn in unit.functions)


class ComplexityAnalyzer:
    """Computes cyclomatic complexity, nesting depth, and structural metrics from a ParsedUnit."""

    def analyze(self, unit: ParsedUnit) -> ComplexityMetrics:
        per_function = [
            {
                "name": fn.name,
                "class_name": fn.class_name,
                "start_line": fn.start_line,
                "end_line": fn.end_line,
                "cyclomatic_complexity": fn.cyclomatic_complexity,
                "max_nesting_depth": fn.max_nesting_depth,
                "line_count": fn.line_count,
                "is_recursive": fn.is_recursive,
            }
            for fn in unit.functions
        ]

        top_level_loops = sum(
            1 for lp in unit.loops if not _is_inside_any_function(lp.start_line, unit)
        )
        top_level_branches = sum(
            1 for br in unit.branches if not _is_inside_any_function(br.start_line, unit)
        )

        if unit.functions:
            fn_decision_points = sum(max(0, fn.cyclomatic_complexity - 1) for fn in unit.functions)
            total_complexity = 1 + fn_decision_points + top_level_loops + top_level_branches
        else:
            total_complexity = 1 + top_level_loops + top_level_branches

        return ComplexityMetrics(
            cyclomatic_complexity=total_complexity,
            max_nesting_depth=unit.max_nesting_depth,
            total_lines=unit.total_lines,
            code_lines=unit.code_lines,
            function_count=len(unit.functions),
            class_count=len(unit.classes),
            loop_count=len(unit.loops),
            branch_count=len(unit.branches),
            return_count=len(unit.returns),
            per_function_complexity=per_function,
        )
