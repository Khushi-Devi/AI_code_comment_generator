from typing import List, Dict, Any, Optional

class FunctionInfo:
    def __init__(self, name: str, params: List[str], returns: List[str], decorators: List[str], line_number: int, end_line_number: Optional[int] = None, docstring: Optional[str] = None):
        self.name = name
        self.params = params
        self.returns = returns
        self.decorators = decorators
        self.line_number = line_number
        self.end_line_number = end_line_number
        self.docstring = docstring

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "params": self.params,
            "returns": self.returns,
            "decorators": self.decorators,
            "line_number": self.line_number,
            "end_line_number": self.end_line_number,
            "docstring": self.docstring
        }

class AnalysisResult:
    def __init__(
        self,
        language: str,
        functions: List[Dict[str, Any]],
        classes: List[Dict[str, Any]],
        variables: List[Dict[str, Any]],
        loops: List[Dict[str, Any]],
        conditions: List[Dict[str, Any]],
        returns: List[Dict[str, Any]],
        imports: List[Dict[str, Any]],
        complexity: Dict[str, Any],
        comment_targets: List[Dict[str, Any]]
    ):
        self.language = language
        self.functions = functions
        self.classes = classes
        self.variables = variables
        self.loops = loops
        self.conditions = conditions
        self.returns = returns
        self.imports = imports
        self.complexity = complexity
        self.comment_targets = comment_targets

    def to_dict(self) -> Dict[str, Any]:
        return {
            "language": self.language,
            "functions": self.functions,
            "classes": self.classes,
            "variables": self.variables,
            "loops": self.loops,
            "conditions": self.conditions,
            "returns": self.returns,
            "imports": self.imports,
            "complexity": self.complexity,
            "comment_targets": self.comment_targets
        }
