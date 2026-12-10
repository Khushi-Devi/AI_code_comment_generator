"""Tree-sitter parser for Java, C, C++, and JavaScript."""

from __future__ import annotations

import re

import tree_sitter
import tree_sitter_c
import tree_sitter_cpp
import tree_sitter_java
import tree_sitter_javascript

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

_GRAMMARS = {
    "java": tree_sitter_java.language,
    "c": tree_sitter_c.language,
    "cpp": tree_sitter_cpp.language,
    "javascript": tree_sitter_javascript.language,
}

_COMMENT_TYPES = {"comment", "line_comment", "block_comment"}

_CLASS_TYPES = {
    "class_declaration",
    "interface_declaration",
    "enum_declaration",
    "record_declaration",
    "class_specifier",
    "struct_specifier",
}

_FUNCTION_TYPES = {
    "method_declaration",
    "constructor_declaration",
    "function_definition",
    "function_declaration",
    "function_expression",
    "method_definition",
    "arrow_function",
}

_LOOP_TYPES = {
    "for_statement",
    "enhanced_for_statement",
    "for_range_loop",
    "for_in_statement",
    "while_statement",
    "do_statement",
}

_BRANCH_TYPES = {
    "if_statement",
    "switch_statement",
    "switch_expression",
    "try_statement",
    "ternary_expression",
    "conditional_expression",
}


class TreeSitterParser:
    """Unified CST parser using Tree-sitter grammars for Java, C, C++, and JavaScript."""

    def __init__(self, language: str) -> None:
        if language not in _GRAMMARS:
            raise ValueError(f"TreeSitterParser does not support '{language}'")
        self.language = language
        self._ts_language = tree_sitter.Language(_GRAMMARS[language]())
        self._parser = tree_sitter.Parser(self._ts_language)

    def _node_text(self, node: tree_sitter.Node, source_bytes: bytes) -> str:
        return source_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="replace")

    def _extract_syntax_errors(self, root: tree_sitter.Node) -> list[SyntaxErrorInfo]:
        errors: list[SyntaxErrorInfo] = []

        def walk(node: tree_sitter.Node) -> None:
            if node.type == "ERROR" or node.is_missing:
                line = node.start_point[0] + 1
                col = node.start_point[1] + 1
                msg = "Missing syntax token" if node.is_missing else f"Syntax error near '{node.text.decode('utf-8', errors='replace')[:40]}'"
                errors.append(SyntaxErrorInfo(line=line, column=col, message=msg))
                return
            for child in node.children:
                walk(child)

        if root.has_error:
            walk(root)
            if not errors:
                errors.append(SyntaxErrorInfo(line=1, column=1, message="Syntax error detected by parser"))
        return errors

    def _extract_function_name(self, node: tree_sitter.Node, source_bytes: bytes) -> str:
        if node.type in ("method_declaration", "constructor_declaration", "function_declaration", "method_definition"):
            name_node = node.child_by_field_name("name")
            if name_node is not None:
                return self._node_text(name_node, source_bytes)
        if node.type == "function_definition":
            declarator = node.child_by_field_name("declarator")
            while declarator is not None:
                if declarator.type in ("identifier", "field_identifier", "destructor_name"):
                    return self._node_text(declarator, source_bytes)
                inner = declarator.child_by_field_name("declarator")
                if inner is not None:
                    declarator = inner
                    continue
                found = None
                for ch in declarator.children:
                    if ch.type in ("identifier", "field_identifier", "qualified_identifier", "destructor_name"):
                        found = self._node_text(ch, source_bytes)
                        break
                if found:
                    return found
                break
        if node.type == "arrow_function" and node.parent is not None:
            if node.parent.type == "variable_declarator":
                name_node = node.parent.child_by_field_name("name")
                if name_node is not None:
                    return self._node_text(name_node, source_bytes)
            elif node.parent.type == "pair":
                key_node = node.parent.child_by_field_name("key")
                if key_node is not None:
                    return self._node_text(key_node, source_bytes)
        if node.type == "function_expression":
            name_node = node.child_by_field_name("name")
            if name_node is not None:
                return self._node_text(name_node, source_bytes)
            if node.parent is not None and node.parent.type == "variable_declarator":
                var_name = node.parent.child_by_field_name("name")
                if var_name is not None:
                    return self._node_text(var_name, source_bytes)
        return "<anonymous>"

    def _extract_parameters(self, node: tree_sitter.Node, source_bytes: bytes) -> list[str]:
        params_node = node.child_by_field_name("parameters")
        if params_node is None and node.type == "function_definition":
            declarator = node.child_by_field_name("declarator")
            while declarator is not None:
                p = declarator.child_by_field_name("parameters")
                if p is not None:
                    params_node = p
                    break
                declarator = declarator.child_by_field_name("declarator")
        if params_node is None:
            for ch in node.children:
                if ch.type in ("formal_parameters", "parameter_list"):
                    params_node = ch
                    break
        if params_node is None:
            return []

        params: list[str] = []
        for ch in params_node.named_children:
            text = self._node_text(ch, source_bytes).strip()
            if text and text != "void":
                params.append(text)
        return params

    def _extract_class_name(self, node: tree_sitter.Node, source_bytes: bytes) -> str:
        name_node = node.child_by_field_name("name")
        if name_node is not None:
            return self._node_text(name_node, source_bytes)
        for ch in node.named_children:
            if ch.type in ("identifier", "type_identifier"):
                return self._node_text(ch, source_bytes)
        return "<anonymous>"

    def _has_leading_doc_comment(self, node: tree_sitter.Node) -> bool:
        prev = node.prev_sibling
        if prev is not None and prev.type in _COMMENT_TYPES:
            return True
        return False

    def parse(self, code: str) -> ParsedUnit:
        source_bytes = code.encode("utf-8")
        tree = self._parser.parse(source_bytes)
        root = tree.root_node

        lines = code.splitlines()
        total_lines = len(lines)

        syntax_errors = self._extract_syntax_errors(root)
        syntax_valid = len(syntax_errors) == 0

        functions: list[FunctionInfo] = []
        classes: list[ClassInfo] = []
        loops: list[LoopInfo] = []
        branches: list[BranchInfo] = []
        returns: list[ReturnInfo] = []
        signals: list[AlgorithmicSignal] = []
        existing_comments: list[ExistingComment] = []

        seen_signals: set[tuple[str, int]] = set()
        class_stack: list[ClassInfo] = []
        func_stack: list[dict] = []
        nesting_depth = 0
        max_nesting_depth = 0

        def add_signal(kind: str, line: int, detail: str) -> None:
            key = (kind, line)
            if key not in seen_signals:
                seen_signals.add(key)
                signals.append(AlgorithmicSignal(kind=kind, line=line, detail=detail))

        def scan_tokens_for_signals(node: tree_sitter.Node) -> None:
            text = self._node_text(node, source_bytes)
            line = node.start_point[0] + 1
            if node.type in ("binary_expression", "update_expression", "assignment_expression"):
                if any(op in text for op in ("<<", ">>", " & ", " | ", " ^ ", "&=", "|=", "^=")):
                    add_signal("bit_manipulation", line, "Bitwise operator expression")
                if re.search(r"/\s*2\b|>>\s*1\b", text):
                    add_signal("sorting_or_searching", line, "Halving / midpoint calculation")
            elif node.type == "identifier":
                low = text.lower()
                if low in ("dp", "memo", "table", "cache"):
                    add_signal("dynamic_programming", line, f"DP state identifier '{text}'")
                elif low in ("visited", "queue", "adj", "graph", "neighbors"):
                    add_signal("tree_or_graph_pattern", line, f"Graph traversal identifier '{text}'")
                elif low in ("mid", "pivot", "partition"):
                    add_signal("sorting_or_searching", line, f"Search/sort identifier '{text}'")
                elif text in ("left", "right", "children", "next", "parent") and node.parent is not None:
                    if node.parent.type in ("field_access", "member_expression", "field_expression", "variable_declarator"):
                        add_signal("tree_or_graph_pattern", line, f"Tree/graph node field '{text}'")
            elif node.type in ("field_identifier", "property_identifier"):
                if text in ("left", "right", "children", "next", "neighbors", "parent"):
                    add_signal("tree_or_graph_pattern", line, f"Tree/graph node field '{text}'")

        def walk(node: tree_sitter.Node) -> None:
            nonlocal nesting_depth, max_nesting_depth

            if node.type in _COMMENT_TYPES:
                c_text = self._node_text(node, source_bytes)
                kind = "block" if c_text.startswith("/*") else "inline"
                existing_comments.append(
                    ExistingComment(line=node.start_point[0] + 1, text=c_text, kind=kind)
                )
                return

            scan_tokens_for_signals(node)

            # Track calls inside functions
            if node.type in ("call_expression", "method_invocation"):
                fn_node = node.child_by_field_name("function") or node.child_by_field_name("name")
                if fn_node is not None and func_stack:
                    called = self._node_text(fn_node, source_bytes).split(".")[-1].split("->")[-1].strip()
                    if called:
                        ctx = func_stack[-1]
                        ctx["calls"].append(called)
                        if called == ctx["name"]:
                            ctx["is_recursive"] = True
                        if called in ("pop_back", "pop", "remove") and ctx["is_recursive"]:
                            add_signal(
                                "backtracking",
                                node.start_point[0] + 1,
                                f"State rollback '{called}()' in recursive function",
                            )

            if node.type == "return_statement":
                expr = self._node_text(node, source_bytes).replace("return", "", 1).rstrip(";").strip()
                returns.append(ReturnInfo(line=node.start_point[0] + 1, expression=expr))
                if func_stack:
                    func_stack[-1]["returns"] += 1

            # Class / Struct
            if node.type in _CLASS_TYPES:
                # Ignore forward declarations without body
                has_body = any(
                    ch.type in ("class_body", "interface_body", "enum_body", "field_declaration_list")
                    for ch in node.children
                )
                if has_body:
                    cls = ClassInfo(
                        name=self._extract_class_name(node, source_bytes),
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        methods=[],
                        base_classes=[],
                        has_docstring=self._has_leading_doc_comment(node),
                    )
                    classes.append(cls)
                    class_stack.append(cls)
                    for ch in node.children:
                        walk(ch)
                    class_stack.pop()
                    return

            # Function / Method
            if node.type in _FUNCTION_TYPES:
                name = self._extract_function_name(node, source_bytes)
                params = self._extract_parameters(node, source_bytes)
                in_class = class_stack[-1] if class_stack else None
                if in_class is not None and name != "<anonymous>":
                    in_class.methods.append(name)

                ctx = {
                    "name": name,
                    "complexity": 1,
                    "nesting": 0,
                    "max_nesting": 0,
                    "loops": 0,
                    "branches": 0,
                    "returns": 0,
                    "calls": [],
                    "is_recursive": False,
                }
                func_stack.append(ctx)
                for ch in node.children:
                    walk(ch)
                func_stack.pop()

                start_line = node.start_point[0] + 1
                end_line = node.end_point[0] + 1

                if ctx["is_recursive"]:
                    add_signal("recursion", start_line, f"Function '{name}' invokes itself recursively")
                    if ctx["loops"] > 0:
                        add_signal(
                            "backtracking",
                            start_line,
                            f"Function '{name}' combines loops and recursion",
                        )
                if ctx["max_nesting"] >= 2:
                    add_signal(
                        "nested_control_flow",
                        start_line,
                        f"Function '{name}' reaches nesting depth {ctx['max_nesting']}",
                    )

                functions.append(
                    FunctionInfo(
                        name=name,
                        start_line=start_line,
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
                        line_count=max(1, end_line - start_line + 1),
                        has_docstring=self._has_leading_doc_comment(node),
                        calls=sorted(set(ctx["calls"])),
                    )
                )
                return

            # Loops
            if node.type in _LOOP_TYPES:
                nesting_depth += 1
                if nesting_depth > max_nesting_depth:
                    max_nesting_depth = nesting_depth
                if func_stack:
                    ctx = func_stack[-1]
                    ctx["nesting"] += 1
                    ctx["max_nesting"] = max(ctx["max_nesting"], ctx["nesting"])
                    ctx["complexity"] += 1
                    ctx["loops"] += 1

                cond_node = node.child_by_field_name("condition")
                cond_text = self._node_text(cond_node, source_bytes) if cond_node else lines[node.start_point[0]].strip()
                loops.append(
                    LoopInfo(
                        kind=node.type.replace("_statement", ""),
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        nesting_depth=nesting_depth,
                        condition=cond_text,
                    )
                )
                for ch in node.children:
                    walk(ch)
                nesting_depth -= 1
                if func_stack:
                    func_stack[-1]["nesting"] -= 1
                return

            # Branches
            if node.type in _BRANCH_TYPES:
                if node.type in ("ternary_expression", "conditional_expression"):
                    if func_stack:
                        func_stack[-1]["complexity"] += 1
                        func_stack[-1]["branches"] += 1
                    for ch in node.children:
                        walk(ch)
                    return

                nesting_depth += 1
                if nesting_depth > max_nesting_depth:
                    max_nesting_depth = nesting_depth
                if func_stack:
                    ctx = func_stack[-1]
                    ctx["nesting"] += 1
                    ctx["max_nesting"] = max(ctx["max_nesting"], ctx["nesting"])
                    ctx["complexity"] += 1
                    ctx["branches"] += 1

                cond_node = node.child_by_field_name("condition")
                cond_text = self._node_text(cond_node, source_bytes) if cond_node else node.type
                branches.append(
                    BranchInfo(
                        kind=node.type.replace("_statement", ""),
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        nesting_depth=nesting_depth,
                        condition=cond_text,
                    )
                )
                for ch in node.children:
                    walk(ch)
                nesting_depth -= 1
                if func_stack:
                    func_stack[-1]["nesting"] -= 1
                return

            # Extra complexity for switch cases & logical && / ||
            if node.type in ("switch_case", "case_statement", "catch_clause"):
                if func_stack:
                    func_stack[-1]["complexity"] += 1
            elif node.type == "binary_expression":
                op_node = node.child_by_field_name("operator")
                if op_node is not None and self._node_text(op_node, source_bytes) in ("&&", "||"):
                    if func_stack:
                        func_stack[-1]["complexity"] += 1

            for ch in node.children:
                walk(ch)

        walk(root)

        comment_lines = {c.line for c in existing_comments}
        code_lines = sum(
            1
            for idx, ln in enumerate(lines, start=1)
            if ln.strip() and idx not in comment_lines
        )

        return ParsedUnit(
            language=self.language,
            syntax_valid=syntax_valid,
            syntax_errors=syntax_errors,
            functions=functions,
            classes=classes,
            loops=loops,
            branches=branches,
            returns=returns,
            algorithmic_signals=signals,
            existing_comments=existing_comments,
            max_nesting_depth=max_nesting_depth,
            total_lines=total_lines,
            code_lines=code_lines,
        )
