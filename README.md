# JOVAC — AI Code Comment Generator / Local AI Studio

Automatic language detection, grammar-based source analysis and local AI comment generation.

## Start on Windows
1. Extract this ZIP into a new folder. Keep the older project as a backup.
2. Stop the older application if port 5000 is in use.
3. Open the inner jovac folder and double-click run_app.bat, or run:
   powershell -NoProfile -ExecutionPolicy Bypass -File .\START_PROJECT.ps1
4. First run installs dependencies into .venv (internet required).
5. Ollama must be installed. The launcher checks for qwen2.5-coder:3b.
6. Open http://127.0.0.1:5000.

## Language detection
Paste or upload Python, Java, C, C++ or JavaScript. There is no manual selector.
Python uses its native AST; other languages use Tree-sitter grammars.
Detection combines parser acceptance and structural/lexical evidence. Ambiguous snippets
may require fuller source; C/C++ shared syntax may be labeled C with an ambiguity note.
Grammar parsing is not compilation or type checking. Submitted code is never executed.

## Validation
Python AST comparison ignores recognized docstrings, which may change __doc__.
Other languages compare grammar-tree structure and non-comment token text.
Rejected model output returns the original source. This is not a formal guarantee of
identical runtime behavior. AI comment accuracy still requires review.

## Test
After the launcher installs dependencies, open another PowerShell in this folder:
    .\.venv\Scripts\python.exe -m unittest discover -s tests -v

## Release verification
13 tests passed in the packaging environment;Python compilation and
JavaScript syntax checks passed. Live browser, Windows launcher, real Ollama inference
and installed multi-language parser behavior have not been verified here.
Syntax highlighting uses an optional CDN; the interface can still operate without it.
