"""Comment-need scoring using structural complexity and non-complexity algorithmic signals."""

from __future__ import annotations

from backend.models.schemas import (
    CommentTarget,
    ComplexityMetrics,
    ParsedUnit,
)

_SIGNAL_WEIGHTS = {
    "recursion": (25.0, "Recursive execution flow"),
    "backtracking": (30.0, "Backtracking / state-search pattern"),
    "dynamic_programming": (28.0, "Dynamic programming / memoization pattern"),
    "bit_manipulation": (24.0, "Bit-level manipulation"),
    "tree_or_graph_pattern": (24.0, "Tree or graph traversal structure"),
    "sorting_or_searching": (20.0, "Divide-and-conquer / search logic"),
    "nested_control_flow": (18.0, "Deeply nested control flow"),
}


def _priority_from_score(score: float) -> str:
    if score >= 55.0:
        return "high"
    if score >= 28.0:
        return "medium"
    return "low"


def _snippet(lines: list[str], start_line: int, end_line: int, max_lines: int = 3) -> str:
    idx_start = max(0, start_line - 1)
    idx_end = min(len(lines), end_line, idx_start + max_lines)
    return "\n".join(lines[idx_start:idx_end]).strip()


class CommentNeedAnalyzer:
    """Identifies functions, classes, and control structures that merit documentation."""

    def analyze(
        self,
        code: str,
        unit: ParsedUnit,
        complexity: ComplexityMetrics,
    ) -> tuple[list[CommentTarget], str, float]:
        lines = code.splitlines()
        targets: list[CommentTarget] = []

        # Score classes
        for cls in unit.classes:
            score = 20.0
            reasons: list[str] = []
            if not cls.has_docstring:
                score += 18.0
                reasons.append("Class lacks documentation")
            if len(cls.methods) >= 2:
                score += min(20.0, len(cls.methods) * 5.0)
                reasons.append(f"Encapsulates {len(cls.methods)} methods")
            if cls.base_classes:
                score += 10.0
                reasons.append(f"Inherits from {', '.join(cls.base_classes)}")

            targets.append(
                CommentTarget(
                    line_number=cls.start_line,
                    end_line=cls.end_line,
                    target_type="class",
                    name=cls.name,
                    priority=_priority_from_score(score),
                    score=round(min(100.0, score), 1),
                    reasons=reasons or ["Class definition"],
                    snippet=_snippet(lines, cls.start_line, cls.end_line, 2),
                )
            )

        # Score functions & methods
        for fn in unit.functions:
            score = 12.0
            reasons: list[str] = []

            if not fn.has_docstring:
                score += 15.0
                reasons.append("Missing function/method docstring or header comment")

            if fn.cyclomatic_complexity > 1:
                cc_points = min(28.0, (fn.cyclomatic_complexity - 1) * 6.0)
                score += cc_points
                reasons.append(f"Cyclomatic complexity {fn.cyclomatic_complexity}")

            if fn.max_nesting_depth >= 2:
                score += min(20.0, fn.max_nesting_depth * 7.0)
                reasons.append(f"Control-flow nesting depth {fn.max_nesting_depth}")

            if fn.line_count >= 12:
                score += min(15.0, (fn.line_count - 10) * 0.8)
                reasons.append(f"Non-trivial length ({fn.line_count} lines)")

            if fn.return_count >= 2:
                score += 10.0
                reasons.append(f"Multiple exit paths ({fn.return_count} returns)")

            # Include non-complexity algorithmic signals inside this function's span
            seen_signal_kinds: set[str] = set()
            for sig in unit.algorithmic_signals:
                if fn.start_line <= sig.line <= fn.end_line and sig.kind not in seen_signal_kinds:
                    seen_signal_kinds.add(sig.kind)
                    weight, label = _SIGNAL_WEIGHTS.get(sig.kind, (12.0, sig.kind))
                    score += weight
                    reasons.append(label)

            targets.append(
                CommentTarget(
                    line_number=fn.start_line,
                    end_line=fn.end_line,
                    target_type="function",
                    name=f"{fn.class_name}.{fn.name}" if fn.class_name else fn.name,
                    priority=_priority_from_score(score),
                    score=round(min(100.0, score), 1),
                    reasons=reasons or ["Standard function body"],
                    snippet=_snippet(lines, fn.start_line, fn.end_line, 3),
                )
            )

        # Score notable nested or algorithmically significant loops/branches
        for lp in unit.loops:
            if lp.nesting_depth >= 2 or any(
                lp.start_line <= sig.line <= lp.end_line for sig in unit.algorithmic_signals
            ):
                score = 26.0 + min(30.0, lp.nesting_depth * 10.0)
                reasons = [f"Loop '{lp.kind}' at nesting depth {lp.nesting_depth}"]
                for sig in unit.algorithmic_signals:
                    if lp.start_line <= sig.line <= lp.end_line:
                        reasons.append(sig.detail)
                        score += 12.0
                targets.append(
                    CommentTarget(
                        line_number=lp.start_line,
                        end_line=lp.end_line,
                        target_type="loop",
                        name=f"{lp.kind} loop (line {lp.start_line})",
                        priority=_priority_from_score(score),
                        score=round(min(100.0, score), 1),
                        reasons=reasons[:4],
                        snippet=_snippet(lines, lp.start_line, lp.end_line, 2),
                    )
                )

        # Fallback target for top-level scripts without functions/classes
        if not targets and unit.code_lines > 0:
            score = 18.0 + min(30.0, len(unit.loops) * 10.0 + len(unit.branches) * 8.0)
            score += min(30.0, len(unit.algorithmic_signals) * 15.0)
            reasons = ["Top-level executable script"]
            if unit.algorithmic_signals:
                reasons.extend(sig.detail for sig in unit.algorithmic_signals[:3])
            targets.append(
                CommentTarget(
                    line_number=1,
                    end_line=max(1, unit.total_lines),
                    target_type="block",
                    name="top_level_module",
                    priority=_priority_from_score(score),
                    score=round(min(100.0, score), 1),
                    reasons=reasons,
                    snippet=_snippet(lines, 1, unit.total_lines, 3),
                )
            )

        targets.sort(key=lambda t: (-t.score, t.line_number))

        if targets:
            overall_score = round(max(t.score for t in targets), 1)
        else:
            overall_score = 0.0

        # Boost overall score if multiple algorithmic signals or high complexity exist
        if unit.algorithmic_signals and overall_score < 55.0:
            overall_score = round(min(100.0, overall_score + 15.0), 1)
        if complexity.cyclomatic_complexity >= 6 and overall_score < 60.0:
            overall_score = round(min(100.0, max(overall_score, 60.0)), 1)

        overall_priority = _priority_from_score(overall_score)
        return targets, overall_priority, overall_score
