"""Python source parser built on the Python standard-library AST and tokenize modules."""

from __future__ import annotations

import ast
import io
import tokenize

from backend.models.schemas import (
    AlgorithmicSignal,
    BranchInfo,
    ClassInfo,
    ExistingComment,
    FunctionInfo,
    LoopInfo,
    ParsedUnit,
    ReturnInfo,
    SyntaxErrorInfo,
)

_BITWISE_OPS = (ast.BitAnd, ast.BitOr, ast.BitXor, ast.LShift, ast.RShift)


class _PythonStructureVisitor(ast.NodeVisitor):
    """Collect structural elements, complexity, nesting depth, and algorithmic patterns."""

    def __init__(self, lines: list[str]) -> None:
        self.lines = lines
        self.functions: list[FunctionInfo] = []
        self.classes: list[ClassInfo] = []
        self.loops: list[LoopInfo] = []
        self.branches: list[BranchInfo] = []
        self.returns: list[ReturnInfo] = []
        self.signals: list[AlgorithmicSignal] = []

        self._class_stack: list[ClassInfo] = []
        self._func_stack: list[dict] = []
        self._nesting_depth = 0
        self.max_nesting_depth = 0
        self._seen_signals: set[tuple[str, int]] = set()

    def _line_text(self, lineno: int) -> str:
        if 1 <= lineno <= len(self.lines):
            return self.lines[lineno - 1].strip()
        return ""

    def _add_signal(self, kind: str, line: int, detail: str) -> None:
        key = (kind, line)
        if key not in self._seen_signals:
            self._seen_signals.add(key)
            self.signals.append(AlgorithmicSignal(kind=kind, line=line, detail=detail))

    def _enter_nesting(self) -> int:
        self._nesting_depth += 1
        if self._nesting_depth > self.max_nesting_depth:
            self.max_nesting_depth = self._nesting_depth
        if self._func_stack:
            ctx = self._func_stack[-1]
            ctx["nesting"] += 1
            if ctx["nesting"] > ctx["max_nesting"]:
                ctx["max_nesting"] = ctx["nesting"]
        return self._nesting_depth

    def _exit_nesting(self) -> None:
        self._nesting_depth -= 1
        if self._func_stack:
            self._func_stack[-1]["nesting"] -= 1

    def _bump_complexity(self, amount: int = 1) -> None:
        if self._func_stack:
            self._func_stack[-1]["complexity"] += amount

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        bases = [ast.unparse(b) if hasattr(ast, "unparse") else "" for b in node.bases]
        cls = ClassInfo(
            name=node.name,
            start_line=node.lineno,
            end_line=getattr(node, "end_lineno", node.lineno) or node.lineno,
            methods=[],
            base_classes=[b for b in bases if b],
            has_docstring=ast.get_docstring(node) is not None,
        )
        self.classes.append(cls)
        self._class_stack.append(cls)
        self.generic_visit(node)
        self._class_stack.pop()

    def _handle_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        params = [arg.arg for arg in node.args.posonlyargs]
        params.extend(arg.arg for arg in node.args.args)
        if node.args.vararg:
            params.append(f"*{node.args.vararg.arg}")
        params.extend(arg.arg for arg in node.args.kwonlyargs)
        if node.args.kwarg:
            params.append(f"**{node.args.kwarg.arg}")

        in_class = self._class_stack[-1] if self._class_stack else None
        if in_class is not None:
            in_class.methods.append(node.name)

        # Check decorators for memoization / DP signals
        for dec in node.decorator_list:
            dec_str = ast.unparse(dec) if hasattr(ast, "unparse") else ""
            if any(k in dec_str for k in ("lru_cache", "cache", "memo")):
                self._add_signal(
                    "dynamic_programming",
                    node.lineno,
                    f"Memoization decorator '{dec_str}' on '{node.name}'",
                )

        end_line = getattr(node, "end_lineno", node.lineno) or node.lineno
        ctx = {
            "name": node.name,
            "complexity": 1,
            "nesting": 0,
            "max_nesting": 0,
            "loops": 0,
            "branches": 0,
            "returns": 0,
            "calls": [],
            "is_recursive": False,
        }
        self._func_stack.append(ctx)
        self.generic_visit(node)
        self._func_stack.pop()

        if ctx["is_recursive"]:
            self._add_signal(
                "recursion",
                node.lineno,
                f"Function '{node.name}' invokes itself recursively",
            )
            # Detect backtracking when recursion happens inside a loop or with state undo
            if ctx["loops"] > 0:
                self._add_signal(
                    "backtracking",
                    node.lineno,
                    f"Function '{node.name}' combines iteration and recursion (search/backtracking pattern)",
                )

        if ctx["max_nesting"] >= 2:
            self._add_signal(
                "nested_control_flow",
                node.lineno,
                f"Function '{node.name}' reaches nesting depth {ctx['max_nesting']}",
            )

        self.functions.append(
            FunctionInfo(
                name=node.name,
                start_line=node.lineno,
                end_line=end_line,
                parameters=params,
                return_count=ctx["returns"],
                is_method=in_class is not None,
                class_name=in_class.name if in_class else None,
                is_recursive=ctx["is_recursive"],
                cyclomatic_complexity=ctx["complexity"],
                max_nesting_depth=ctx["max_nesting"],
                loop_count=ctx["loops"],
                branch_count=ctx["branches"],
                line_count=max(1, end_line - node.lineno + 1),
                has_docstring=ast.get_docstring(node) is not None,
                calls=sorted(set(ctx["calls"])),
            )
        )

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._handle_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._handle_function(node)

    def _visit_loop(self, node: ast.AST, kind: str, condition: str) -> None:
        depth = self._enter_nesting()
        end_line = getattr(node, "end_lineno", node.lineno) or node.lineno
        self.loops.append(
            LoopInfo(
                kind=kind,
                start_line=node.lineno,
                end_line=end_line,
                nesting_depth=depth,
                condition=condition,
            )
        )
        self._bump_complexity(1)
        if self._func_stack:
            self._func_stack[-1]["loops"] += 1
        self.generic_visit(node)
        self._exit_nesting()

    def visit_For(self, node: ast.For) -> None:
        cond = self._line_text(node.lineno)
        self._visit_loop(node, "for", cond)

    def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
        cond = self._line_text(node.lineno)
        self._visit_loop(node, "async_for", cond)

    def visit_While(self, node: ast.While) -> None:
        cond = ast.unparse(node.test) if hasattr(ast, "unparse") else self._line_text(node.lineno)
        self._visit_loop(node, "while", cond)

    def visit_If(self, node: ast.If) -> None:
        depth = self._enter_nesting()
        end_line = getattr(node, "end_lineno", node.lineno) or node.lineno
        cond = ast.unparse(node.test) if hasattr(ast, "unparse") else self._line_text(node.lineno)
        self.branches.append(
            BranchInfo(
                kind="if",
                start_line=node.lineno,
                end_line=end_line,
                nesting_depth=depth,
                condition=cond,
            )
        )
        self._bump_complexity(1)
        if self._func_stack:
            self._func_stack[-1]["branches"] += 1
        self.generic_visit(node)
        self._exit_nesting()

    def visit_Try(self, node: ast.Try) -> None:
        depth = self._enter_nesting()
        end_line = getattr(node, "end_lineno", node.lineno) or node.lineno
        self.branches.append(
            BranchInfo(
                kind="try",
                start_line=node.lineno,
                end_line=end_line,
                nesting_depth=depth,
                condition="try/except",
            )
        )
        self._bump_complexity(max(1, len(node.handlers)))
        if self._func_stack:
            self._func_stack[-1]["branches"] += len(node.handlers)
        self.generic_visit(node)
        self._exit_nesting()

    def visit_IfExp(self, node: ast.IfExp) -> None:
        self._bump_complexity(1)
        if self._func_stack:
            self._func_stack[-1]["branches"] += 1
        self.generic_visit(node)

    def visit_BoolOp(self, node: ast.BoolOp) -> None:
        # Each boolean operator adds decision paths (len(values) - 1)
        self._bump_complexity(max(1, len(node.values) - 1))
        self.generic_visit(node)

    def visit_Return(self, node: ast.Return) -> None:
        expr = ast.unparse(node.value) if (node.value is not None and hasattr(ast, "unparse")) else ""
        self.returns.append(ReturnInfo(line=node.lineno, expression=expr))
        if self._func_stack:
            self._func_stack[-1]["returns"] += 1
        self.generic_visit(node)

    def visit_BinOp(self, node: ast.BinOp) -> None:
        if isinstance(node.op, _BITWISE_OPS):
            self._add_signal(
                "bit_manipulation",
                node.lineno,
                f"Bitwise operation '{type(node.op).__name__}'",
            )
        elif isinstance(node.op, ast.FloorDiv) and isinstance(node.right, ast.Constant) and node.right.value == 2:
            self._add_signal(
                "sorting_or_searching",
                node.lineno,
                "Midpoint/halving integer division (// 2)",
            )
        self.generic_visit(node)

    def visit_AugAssign(self, node: ast.AugAssign) -> None:
        if isinstance(node.op, _BITWISE_OPS):
            self._add_signal(
                "bit_manipulation",
                node.lineno,
                f"Bitwise augmented assignment '{type(node.op).__name__}='",
            )
        self.generic_visit(node)

    def visit_UnaryOp(self, node: ast.UnaryOp) -> None:
        if isinstance(node.op, ast.Invert):
            self._add_signal("bit_manipulation", node.lineno, "Bitwise inversion (~)")
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        call_name = ""
        if isinstance(node.func, ast.Name):
            call_name = node.func.id
        elif isinstance(node.func, ast.Attribute):
            call_name = node.func.attr

        if call_name and self._func_stack:
            ctx = self._func_stack[-1]
            ctx["calls"].append(call_name)
            if call_name == ctx["name"]:
                ctx["is_recursive"] = True
            if call_name in ("pop", "remove") and ctx["is_recursive"]:
                self._add_signal(
                    "backtracking",
                    node.lineno,
                    f"State rollback call '{call_name}()' in recursive function",
                )
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if node.attr in ("left", "right", "children", "neighbors", "parent", "adj"):
            self._add_signal(
                "tree_or_graph_pattern",
                node.lineno,
                f"Hierarchical/graph attribute access '.{node.attr}'",
            )
        self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        lowered = node.id.lower()
        if lowered in ("dp", "memo", "table", "cache"):
            self._add_signal(
                "dynamic_programming",
                node.lineno,
                f"DP state container '{node.id}'",
            )
        elif lowered in ("visited", "queue", "adj", "graph", "in_degree"):
            self._add_signal(
                "tree_or_graph_pattern",
                node.lineno,
                f"Graph traversal structure '{node.id}'",
            )
        elif lowered in ("mid", "pivot", "partition"):
            self._add_signal(
                "sorting_or_searching",
                node.lineno,
                f"Divide-and-conquer / search variable '{node.id}'",
            )
        self.generic_visit(node)


class PythonParser:
    """AST-based parser for Python source code."""

    language = "python"

    def parse(self, code: str) -> ParsedUnit:
        lines = code.splitlines()
        total_lines = len(lines)
        code_lines = sum(1 for ln in lines if ln.strip() and not ln.strip().startswith("#"))

        existing_comments: list[ExistingComment] = []
        try:
            tokens = tokenize.generate_tokens(io.StringIO(code).readline)
            for tok in tokens:
                if tok.type == tokenize.COMMENT:
                    existing_comments.append(
                        ExistingComment(line=tok.start[0], text=tok.string, kind="inline")
                    )
        except (tokenize.TokenError, IndentationError):
            pass

        try:
            tree = ast.parse(code)
        except SyntaxError as exc:
            return ParsedUnit(
                language=self.language,
                syntax_valid=False,
                syntax_errors=[
                    SyntaxErrorInfo(
                        line=exc.lineno or 1,
                        column=exc.offset or 1,
                        message=exc.msg or str(exc),
                    )
                ],
                existing_comments=existing_comments,
                total_lines=total_lines,
                code_lines=code_lines,
            )

        visitor = _PythonStructureVisitor(lines)
        visitor.visit(tree)

        return ParsedUnit(
            language=self.language,
            syntax_valid=True,
            syntax_errors=[],
            functions=visitor.functions,
            classes=visitor.classes,
            loops=visitor.loops,
            branches=visitor.branches,
            returns=visitor.returns,
            algorithmic_signals=visitor.signals,
            existing_comments=existing_comments,
            max_nesting_depth=visitor.max_nesting_depth,
            total_lines=total_lines,
            code_lines=code_lines,
        )
