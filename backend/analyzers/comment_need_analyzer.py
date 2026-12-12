from typing import Dict, Any, List

class CommentNeedAnalyzer:
    """
    Identifies regions in source code that require meaningful comments:
    - Complex functions (multiple parameters, multiple return paths, nested loops)
    - Control flow loops (for, while)
    - Edge-case condition checks (if not ..., if len(...) == 0, null checks)
    - Non-trivial algorithmic logic, mathematical expressions, or state mutations.
    - Excludes trivial lines (simple incrementers, basic assignments).
    """

    def analyze(self, parsed_data: Dict[str, Any], complexity_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        targets = []

        # 1. Functions needing documentation / docstrings
        for func in parsed_data.get("functions", []):
            reason = "Function interface definition and entry contract."
            if len(func.get("params", [])) > 2 or len(func.get("returns", [])) > 1:
                reason = "Complex function with multiple parameters or exit branches."
            targets.append({
                "type": "function",
                "name": func.get("name"),
                "line_number": func.get("line_number"),
                "reason": reason,
                "priority": "HIGH"
            })

        # 2. Loops needing explanatory comments
        for loop in parsed_data.get("loops", []):
            nesting = loop.get("nesting_level", 0)
            reason = f"{loop.get('type')} loop iteration logic."
            if nesting >= 1:
                reason = f"Nested {loop.get('type')} loop requiring algorithmic clarity."
            targets.append({
                "type": "loop",
                "target": loop.get("target") or loop.get("iter_or_test"),
                "line_number": loop.get("line_number"),
                "reason": reason,
                "priority": "HIGH" if nesting >= 1 else "MEDIUM"
            })

        # 3. Non-trivial conditions (guard clauses, edge cases)
        for cond in parsed_data.get("conditions", []):
            cond_expr = cond.get("condition", "")
            is_guard_clause = any(kw in cond_expr.lower() for kw in ("not ", "is none", "== 0", "< 0", "null", "undefined"))
            reason = "Conditional logic branch."
            if is_guard_clause:
                reason = "Guard clause handling empty/invalid edge cases."
            targets.append({
                "type": "condition",
                "expression": cond_expr,
                "line_number": cond.get("line_number"),
                "reason": reason,
                "priority": "HIGH" if is_guard_clause else "MEDIUM"
            })

        # 4. Overall Need Level
        return targets

    def get_comment_need_level(self, targets: List[Dict[str, Any]], complexity_rating: str) -> str:
        if complexity_rating == "High" or len(targets) >= 4:
            return "High"
        elif complexity_rating == "Medium" or len(targets) >= 2:
            return "Medium"
        else:
            return "Low"
