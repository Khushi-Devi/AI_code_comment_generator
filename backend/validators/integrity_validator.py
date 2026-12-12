import ast
from backend.config import Config
from backend.parsers.treesitter_parser import token_signature

def normalize_docstrings(tree):
    # Ignore documentation strings only in recognized docstring positions.
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant) and isinstance(node.body[0].value.value, str):
                node.body.pop(0)
    return ast.dump(tree, include_attributes=False)

class IntegrityValidator:
    def validate_integrity(self, original_code, generated_code, language="python"):
        lang = Config.normalize_language(language)
        try:
            if lang == "python":
                equal = normalize_docstrings(ast.parse(original_code)) == normalize_docstrings(ast.parse(generated_code))
            else:
                equal = token_signature(original_code, lang) == token_signature(generated_code, lang)
            return (True, None) if equal else (False, "Executable code changed; original source retained.")
        except (SyntaxError, ValueError, ImportError) as exc:
            return False, str(exc)
