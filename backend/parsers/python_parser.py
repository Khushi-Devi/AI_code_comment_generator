import ast
from typing import Dict, Any, List, Optional

class PythonASTVisitor(ast.NodeVisitor):
    def __init__(self, source_code: str):
        self.source_code = source_code
        self.lines = source_code.splitlines()
        self.functions: List[Dict[str, Any]] = []
        self.classes: List[Dict[str, Any]] = []
        self.variables: List[Dict[str, Any]] = []
        self.loops: List[Dict[str, Any]] = []
        self.conditions: List[Dict[str, Any]] = []
        self.returns: List[Dict[str, Any]] = []
        self.imports: List[Dict[str, Any]] = []
        self._current_nesting = 0

    def visit_Import(self, node: ast.Import):
        for alias in node.names:
            self.imports.append({
                "name": alias.name,
                "asname": alias.asname,
                "line_number": node.lineno
            })
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom):
        module = node.module or ""
        for alias in node.names:
            self.imports.append({
                "module": module,
                "name": alias.name,
                "asname": alias.asname,
                "line_number": node.lineno
            })
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef):
        methods = [n.name for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        bases = []
        for base in node.bases:
            if isinstance(base, ast.Name):
                bases.append(base.id)
            elif isinstance(base, ast.Attribute):
                bases.append(f"{self._get_attribute_name(base)}")
        
        self.classes.append({
            "name": node.name,
            "bases": bases,
            "methods": methods,
            "line_number": node.lineno,
            "end_line_number": getattr(node, 'end_lineno', node.lineno)
        })
        self._current_nesting += 1
        self.generic_visit(node)
        self._current_nesting -= 1

    def visit_FunctionDef(self, node: ast.FunctionDef):
        self._process_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        self._process_function(node, is_async=True)

    def _process_function(self, node, is_async: bool = False):
        params = []
        for arg in node.args.args:
            params.append(arg.arg)
        if node.args.vararg:
            params.append(f"*{node.args.vararg.arg}")
        if node.args.kwarg:
            params.append(f"**{node.args.kwarg.arg}")

        decorators = []
        for dec in node.decorator_list:
            if isinstance(dec, ast.Name):
                decorators.append(dec.id)
            elif isinstance(dec, ast.Attribute):
                decorators.append(self._get_attribute_name(dec))
            elif isinstance(dec, ast.Call):
                if isinstance(dec.func, ast.Name):
                    decorators.append(dec.func.id)
                elif isinstance(dec.func, ast.Attribute):
                    decorators.append(self._get_attribute_name(dec.func))

        # Extract docstring if present
        docstring = ast.get_docstring(node)

        # Collect returns inside this function
        function_returns = []
        for child in ast.walk(node):
            if isinstance(child, ast.Return):
                expr_str = ""
                if child.value:
                    expr_str = ast.unparse(child.value) if hasattr(ast, 'unparse') else "expression"
                function_returns.append(expr_str)

        self.functions.append({
            "name": node.name,
            "params": params,
            "returns": function_returns,
            "decorators": decorators,
            "is_async": is_async,
            "line_number": node.lineno,
            "end_line_number": getattr(node, 'end_lineno', node.lineno),
            "docstring": docstring,
            "nesting_level": self._current_nesting
        })

        self._current_nesting += 1
        self.generic_visit(node)
        self._current_nesting -= 1

    def visit_Assign(self, node: ast.Assign):
        targets = []
        for t in node.targets:
            if isinstance(t, ast.Name):
                targets.append(t.id)
            elif isinstance(t, ast.Attribute):
                targets.append(self._get_attribute_name(t))
        val_repr = ast.unparse(node.value) if hasattr(ast, 'unparse') else ""
        for t in targets:
            self.variables.append({
                "name": t,
                "value_repr": val_repr,
                "line_number": node.lineno
            })
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign):
        if isinstance(node.target, ast.Name):
            var_name = node.target.id
            val_repr = ast.unparse(node.value) if node.value and hasattr(ast, 'unparse') else ""
            self.variables.append({
                "name": var_name,
                "value_repr": val_repr,
                "line_number": node.lineno
            })
        self.generic_visit(node)

    def visit_For(self, node: ast.For):
        self._process_loop(node, loop_type="For")

    def visit_While(self, node: ast.While):
        self._process_loop(node, loop_type="While")

    def _process_loop(self, node, loop_type: str):
        target_repr = ast.unparse(node.target) if hasattr(node, 'target') and hasattr(ast, 'unparse') else ""
        iter_repr = ast.unparse(node.iter) if hasattr(node, 'iter') and hasattr(ast, 'unparse') else ""
        test_repr = ast.unparse(node.test) if hasattr(node, 'test') and hasattr(ast, 'unparse') else ""

        self.loops.append({
            "type": loop_type,
            "target": target_repr,
            "iter_or_test": iter_repr or test_repr,
            "line_number": node.lineno,
            "end_line_number": getattr(node, 'end_lineno', node.lineno),
            "nesting_level": self._current_nesting
        })

        self._current_nesting += 1
        self.generic_visit(node)
        self._current_nesting -= 1

    def visit_If(self, node: ast.If):
        test_expr = ast.unparse(node.test) if hasattr(ast, 'unparse') else "condition"
        self.conditions.append({
            "type": "If",
            "condition": test_expr,
            "line_number": node.lineno,
            "end_line_number": getattr(node, 'end_lineno', node.lineno),
            "has_else": bool(node.orelse),
            "nesting_level": self._current_nesting
        })

        self._current_nesting += 1
        self.generic_visit(node)
        self._current_nesting -= 1

    def visit_Return(self, node: ast.Return):
        val_repr = ast.unparse(node.value) if node.value and hasattr(ast, 'unparse') else "None"
        self.returns.append({
            "value": val_repr,
            "line_number": node.lineno
        })
        self.generic_visit(node)

    def _get_attribute_name(self, node: ast.Attribute) -> str:
        if isinstance(node.value, ast.Name):
            return f"{node.value.id}.{node.attr}"
        elif isinstance(node.value, ast.Attribute):
            return f"{self._get_attribute_name(node.value)}.{node.attr}"
        return node.attr

class PythonParser:
    def parse(self, source_code: str) -> Dict[str, Any]:
        if not source_code.strip():
            return {
                "success": True,
                "functions": [],
                "classes": [],
                "variables": [],
                "loops": [],
                "conditions": [],
                "returns": [],
                "imports": [],
                "parse_error": None
            }

        try:
            tree = ast.parse(source_code)
            visitor = PythonASTVisitor(source_code)
            visitor.visit(tree)
            return {
                "success": True,
                "functions": visitor.functions,
                "classes": visitor.classes,
                "variables": visitor.variables,
                "loops": visitor.loops,
                "conditions": visitor.conditions,
                "returns": visitor.returns,
                "imports": visitor.imports,
                "parse_error": None
            }
        except SyntaxError as e:
            return {
                "success": False,
                "functions": [],
                "classes": [],
                "variables": [],
                "loops": [],
                "conditions": [],
                "returns": [],
                "imports": [],
                "parse_error": f"SyntaxError at line {e.lineno}: {e.msg}"
            }
