import json
from typing import Dict, Any

class PromptBuilder:
    SYSTEM_PROMPT = """You are an expert software documentation assistant.

Your task is to add meaningful comments to the provided source code.

STRICT RULES:

1. Return ONLY valid source code.
2. Do not provide explanations outside the source code.
3. Preserve the original program logic.
4. Preserve execution paths.
5. Preserve variable names.
6. Preserve function names.
7. Preserve parameter names.
8. Preserve class names.
9. Do not introduce new executable statements.
10. Do not remove existing executable statements.
11. Do not modify algorithms.
12. Do not rewrite the source code.
13. Do not comment obvious syntax.
14. Avoid trivial comments such as:
   "# increment i"
15. Focus on non-obvious algorithmic intent.
16. Explain important edge cases.
17. Explain complex loops and conditions when useful.
18. Explain important state changes.
19. Keep comments concise.
20. Follow the selected comment style.
21. Comments must be syntactically valid for the selected language.
22. Output only the final commented source code.
"""

    STYLE_INSTRUCTIONS = {
        "short": "STYLE: Short - Add concise, single-line high-level comments for non-obvious code blocks.",
        "detailed": "STYLE: Detailed - Explain algorithmic decisions, non-obvious control flow, edge cases, and state changes.",
        "beginner-friendly": "STYLE: Beginner-Friendly - Use simple, accessible explanations suitable for programming students learning logic.",
        "docstring": "STYLE: Docstring - Generate complete docstrings for functions/classes (e.g. triple quotes for Python with Args, Returns, Purpose) and inline comments for complex loops."
    }

    def build_prompt(self, source_code: str, language: str, analysis: Dict[str, Any], comment_style: str = "detailed") -> str:
        style_instr = self.STYLE_INSTRUCTIONS.get(comment_style.lower(), self.STYLE_INSTRUCTIONS["detailed"])
        
        functions_str = json.dumps(analysis.get("functions", []), indent=2)
        loops_str = json.dumps(analysis.get("loops", []), indent=2)
        conditions_str = json.dumps(analysis.get("conditions", []), indent=2)
        complexity_str = json.dumps(analysis.get("complexity", {}), indent=2)
        targets_str = json.dumps(analysis.get("comment_targets", []), indent=2)

        prompt = f"""=== ORIGINAL SOURCE CODE ({language.upper()}) ===
```
{source_code}
```

=== STRUCTURAL ANALYSIS METADATA ===
FUNCTIONS:
{functions_str}

CONTROL FLOW (LOOPS):
{loops_str}

CONTROL FLOW (CONDITIONS):
{conditions_str}

COMPLEXITY METRICS:
{complexity_str}

IDENTIFIED COMMENT-NEED REGIONS:
{targets_str}

=== SELECTED COMMENT STYLE ===
{style_instr}

=== STRICT OUTPUT REQUIREMENT ===
Output ONLY the final commented source code. Do NOT wrap in conversational text. Do NOT modify any executable code.
"""
        return prompt
