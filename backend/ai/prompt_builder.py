"""AST-guided prompt construction for meaningful, non-redundant code comments."""

from __future__ import annotations

import json

from backend.config import SUPPORTED_COMMENT_STYLES
from backend.models.schemas import AnalysisResult

_STYLE_GUIDANCE = {
    "short": (
        "SHORT style: Generate concise 1-line comments focused only on key algorithmic intent, "
        "non-obvious invariants, edge cases, or loop termination conditions. "
        "Use comment type 'inline'."
    ),
    "detailed": (
        "DETAILED style: Generate thorough comments explaining the algorithm, design rationale, "
        "complexity/invariant considerations, state transitions, and non-obvious branches. "
        "Use comment type 'inline'."
    ),
    "beginner": (
        "BEGINNER-FRIENDLY style: Explain the implementation clearly for students learning data structures "
        "and algorithms. Clarify how recursion, loops, base cases, or conditions achieve the goal without "
        "merely repeating syntax. Use comment type 'inline'."
    ),
    "docstring": (
        "DOCSTRING style: Generate formal documentation comments ('docstring' type) for classes, functions, "
        "and methods (describing purpose, parameters, return values, and algorithmic behaviour), plus sparse "
        "'inline' comments only where internal logic is non-obvious."
    ),
}


class PromptBuilder:
    """Constructs structured prompts combining line-numbered source code and AST analysis."""

    def build(
        self,
        code: str,
        analysis: AnalysisResult,
        style: str = "short",
    ) -> tuple[str, str]:
        normalized_style = style.strip().lower()
        if normalized_style not in SUPPORTED_COMMENT_STYLES:
            raise ValueError(
                f"Unsupported comment style '{style}'. Supported: {', '.join(SUPPORTED_COMMENT_STYLES)}."
            )

        numbered_lines = "\n".join(
            f"{idx}: {line}" for idx, line in enumerate(code.splitlines(), start=1)
        )

        structural_context = {
            "language": analysis.language,
            "complexity": {
                "cyclomatic_complexity": analysis.complexity.cyclomatic_complexity,
                "max_nesting_depth": analysis.complexity.max_nesting_depth,
                "function_count": analysis.complexity.function_count,
                "class_count": analysis.complexity.class_count,
                "loop_count": analysis.complexity.loop_count,
                "branch_count": analysis.complexity.branch_count,
            },
            "functions": [
                {
                    "name": f.name,
                    "lines": f"{f.start_line}-{f.end_line}",
                    "params": f.parameters,
                    "recursive": f.is_recursive,
                    "complexity": f.cyclomatic_complexity,
                    "nesting": f.max_nesting_depth,
                }
                for f in analysis.functions
            ],
            "classes": [
                {
                    "name": c.name,
                    "lines": f"{c.start_line}-{c.end_line}",
                    "methods": c.methods,
                }
                for c in analysis.classes
            ],
            "algorithmic_signals": [
                {"kind": s.kind, "line": s.line, "detail": s.detail}
                for s in analysis.algorithmic_signals
            ],
            "priority_comment_targets": [
                {
                    "line": t.line_number,
                    "type": t.target_type,
                    "name": t.name,
                    "priority": t.priority,
                    "reasons": t.reasons,
                }
                for t in analysis.comment_targets[:12]
            ],
        }

        system_prompt = (
            "You are a senior software engineer writing high-signal, non-redundant source-code comments.\n"
            "CRITICAL RULES:\n"
            "1. NEVER rewrite, modify, or output full source code.\n"
            "2. Return ONLY a valid JSON object matching this exact schema:\n"
            '   {"comments": [{"line": <1-based int>, "target": "<symbol or block>", '
            '"type": "inline" | "docstring", "text": "<comment text without # or // or /**>", '
            '"reason": "<brief rationale>"}]}\n'
            "3. Explain WHY an operation is needed, algorithmic intent, invariants, edge cases, or termination.\n"
            "4. NEVER write redundant syntax restatements like 'Increment i', 'Return result', or 'Loop over list'.\n"
            "5. Focus on the priority_comment_targets and algorithmic_signals identified by static analysis; "
            "do not comment every single line.\n"
            f"6. {_STYLE_GUIDANCE[normalized_style]}"
        )

        user_prompt = (
            f"Language: {analysis.language}\n"
            f"Requested comment style: {normalized_style}\n\n"
            "Static & Algorithmic Analysis Context (JSON):\n"
            f"{json.dumps(structural_context, indent=2)}\n\n"
            "Numbered Source Code:\n"
            f"```{analysis.language}\n{numbered_lines}\n```\n\n"
            "Return ONLY the JSON object with the 'comments' array."
        )

        return system_prompt, user_prompt
