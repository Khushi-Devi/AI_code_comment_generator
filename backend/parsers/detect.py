"""Detect using syntax validation plus language-specific structural evidence."""
import ast
import re
from backend.parsers.treesitter_parser import validate_tree, walk

LANGUAGES = ("python","java","c","cpp","javascript")
LABELS = {"python":"Python","java":"Java","c":"C","cpp":"C++","javascript":"JavaScript"}
def detect(code):
    if not code.strip():
        raise ValueError("Paste source code first.")
    valid = {}
    try:
        ast.parse(code)
        valid["python"] = 0
    except (SyntaxError, ValueError):
        pass
    # Fail explicitly if grammars are not installed, rather than misclassifying.
    for lang in LANGUAGES[1:]:
        try:
            tree = validate_tree(code, lang)
            types = {n.type for n in walk(tree.root_node)}
            valid[lang] = 0
            if lang == "java" and types & {"class_declaration","method_declaration","import_declaration","interface_declaration"}:
                valid[lang] += 4
            if lang == "javascript" and types & {"lexical_declaration","arrow_function","function_declaration","import_statement","export_statement"}:
                valid[lang] += 4
            if lang == "cpp" and types & {"namespace_definition","template_declaration","class_specifier","using_declaration"}:
                valid[lang] += 5
            if lang in ("c","cpp") and types & {"function_definition","preproc_include","declaration"}:
                valid[lang] += 2
        except ValueError:
            pass
        except ImportError as e:
            raise ValueError("Language parsers missing. Run START_PROJECT.ps1 to install dependencies.") from e
    if not valid:
        raise ValueError("No supported language could parse this code. Check syntax and paste a complete program or function.")
    patterns = {
        "python":[r"(?m)^\s*(?:async\s+)?def\s+\w+\s*\(",r"(?m)^\s*(?:from\s+\w+\s+import|import\s+\w+)(?!.*;)",r"\b(?:print|input|range)\s*\(",r"(?m)^\s*(?:if|for|while|class)\b[^\n]*:\s*$"],
        "java":[r"\b(?:public|private|protected)\s+(?:static\s+)?(?:class|void|int|String)\b",r"\bSystem\.out\.",r"\bimport\s+java\.",r"\bScanner\b"],
        "c":[r"#\s*include\s*[<\"](?:stdio|stdlib|string|math)\.h[>\"]",r"\b(?:printf|scanf|malloc|free)\s*\("],
        "cpp":[r"\bstd::",r"#\s*include\s*[<\"](?:iostream|vector|string|algorithm)[>\"]",r"\b(?:cout|cin|namespace|template)\b"],
        "javascript":[r"\b(?:const|let|var)\s+\w+",r"\bconsole\.log\s*\(",r"\bfunction\s+\w+\s*\(",r"=>",r"\b(?:require|export)\b"]
    }
    for lang in valid:
        valid[lang] += sum(3 for pat in patterns[lang] if re.search(pat, code))
    if "python" in valid and re.search(r"(?m)^\\s*\\w+\\s*=\\s*[^;{}]+$", code) and ";" not in code:
        valid["python"] += 1
    ordered = sorted(valid,key=lambda k: valid[k],reverse=True)
    best = ordered[0]
    tied = [k for k in ordered if valid[k] == valid[best]]
    # Common C/C++ syntax is intentionally classified as C with a visible ambiguity note.
    if len(tied)>1 and set(tied)=={"c","cpp"}:
        best="c"
    elif len(tied)>1:
        raise ValueError("Language is ambiguous (" + ", ".join(LABELS[k] for k in tied) + "). Paste a fuller code sample with language-specific syntax.")
    return {"language":best,"label":LABELS[best],"ambiguous":len(tied)>1,"note":"C/C++ shared syntax; using C grammar." if len(tied)>1 else "Detected from syntax and language-specific features."}
