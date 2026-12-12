from typing import Dict, Any
from backend.parsers.parser_factory import ParserFactory
from backend.analyzers.complexity_analyzer import ComplexityAnalyzer
from backend.analyzers.comment_need_analyzer import CommentNeedAnalyzer

class ASTAnalyzer:
    def __init__(self):
        self.complexity_analyzer = ComplexityAnalyzer()
        self.comment_need_analyzer = CommentNeedAnalyzer()

    def analyze_code(self, source_code: str, language: str = "python") -> Dict[str, Any]:
        try:
            parser = ParserFactory.get_parser(language)
        except ValueError as exc:
            return {
                "success": False,
                "language": language,
                "parse_error": str(exc),
                "functions": [],
                "classes": [],
                "variables": [],
                "loops": [],
                "conditions": [],
                "returns": [],
                "imports": [],
                "complexity": {"cyclomatic_complexity": 0, "max_nesting_depth": 0, "rating": "Low"},
                "comment_targets": [],
                "comment_need_level": "Low"
            }

        parsed = parser.parse(source_code)

        if not parsed.get("success", False):
            return {
                "success": False,
                "language": language,
                "parse_error": parsed.get("parse_error"),
                "functions": [],
                "classes": [],
                "variables": [],
                "loops": [],
                "conditions": [],
                "returns": [],
                "imports": [],
                "complexity": {"cyclomatic_complexity": 0, "max_nesting_depth": 0, "rating": "Low"},
                "comment_targets": [],
                "comment_need_level": "Low"
            }

        complexity = self.complexity_analyzer.analyze(source_code, language, parsed)
        targets = self.comment_need_analyzer.analyze(parsed, complexity)
        need_level = self.comment_need_analyzer.get_comment_need_level(targets, complexity["rating"])

        return {
            "success": True,
            "language": language,
            "parse_error": None,
            "functions": parsed.get("functions", []),
            "classes": parsed.get("classes", []),
            "variables": parsed.get("variables", []),
            "loops": parsed.get("loops", []),
            "conditions": parsed.get("conditions", []),
            "returns": parsed.get("returns", []),
            "imports": parsed.get("imports", []),
            "complexity": complexity,
            "comment_targets": targets,
            "comment_need_level": need_level
        }
