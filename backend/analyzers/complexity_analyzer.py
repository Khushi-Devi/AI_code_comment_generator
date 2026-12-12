import ast
import re
from typing import Dict, Any

class ComplexityAnalyzer:
    """
    Calculates Cyclomatic Complexity V(G) and Maximum Nesting Depth.
    V(G) = 1 + number of decision points (if, elif, for, while, except, bool_op 'and'/'or', ternary).
    Categorizes score into Low (1-5), Medium (6-10), High (11+).
    """

    def analyze(self, source_code: str, language: str, parsed_data: Dict[str, Any]) -> Dict[str, Any]:
        lang = (language or "python").lower()
        if lang == "python":
            score, max_depth = self._analyze_python(source_code)
        else:
            score, max_depth = self._analyze_generic(source_code, lang)

        rating = self._get_rating(score)

        return {
            "cyclomatic_complexity": score,
            "max_nesting_depth": max_depth,
            "rating": rating
        }

    def _analyze_python(self, source_code: str) -> tuple[int, int]:
        if not source_code.strip():
            return 1, 0

        try:
            tree = ast.parse(source_code)
        except Exception:
            return 1, 0

        complexity = 1
        max_depth = 0

        for node in ast.walk(tree):
            if isinstance(node, (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.With, ast.Assert)):
                complexity += 1
            elif isinstance(node, ast.BoolOp):
                # Each operator in 'a and b and c' adds decision points
                complexity += len(node.values) - 1
            elif isinstance(node, ast.IfExp):  # ternary
                complexity += 1

        # Calculate max nesting depth
        max_depth = self._calculate_python_max_depth(tree)
        return complexity, max_depth

    def _calculate_python_max_depth(self, node, current_depth=0) -> int:
        max_d = current_depth
        nesting_types = (ast.If, ast.For, ast.While, ast.Try, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        
        for child in ast.iter_child_nodes(node):
            if isinstance(child, nesting_types):
                d = self._calculate_python_max_depth(child, current_depth + 1)
            else:
                d = self._calculate_python_max_depth(child, current_depth)
            if d > max_d:
                max_d = d
        return max_d

    def _analyze_generic(self, source_code, language):
        from backend.parsers.treesitter_parser import validate_tree
        root = validate_tree(source_code, language).root_node
        decisions = {"if_statement","for_statement","for_in_statement","enhanced_for_statement","while_statement","do_statement","case_statement","switch_case","catch_clause","conditional_expression","ternary_expression"}
        score, max_depth = 1, 0
        stack = [(root,0)]
        while stack:
            node, depth = stack.pop()
            if node.type in decisions:
                score += 1
                depth += 1
            if node.type in ("&&","||"):
                score += 1
            max_depth = max(max_depth,depth)
            stack.extend((child,depth) for child in node.children)
        return score,max_depth

    def _get_rating(self, score: int) -> str:
        if score <= 5:
            return "Low"
        elif score <= 10:
            return "Medium"
        else:
            return "High"
