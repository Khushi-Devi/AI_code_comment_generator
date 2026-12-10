# JOVAC Studio — AI-Based Code Comment Generator

JOVAC Studio is a privacy-preserving, AST-guided code comment generator powered by a local **Qwen2.5-Coder 3B** model via **Ollama**, built with Python, Flask, Tree-sitter, and Monaco Editor.

It generates meaningful, non-redundant comments across five programming languages while preserving original executable code through structural and token-level integrity validation.

---

## Supported Languages

| Language   | Parser Backend          | Extensions |
|------------|-------------------------|------------|
| Python     | Python `ast` + `tokenize` | `.py`, `.pyw` |
| Java       | `tree-sitter-java`      | `.java` |
| C          | `tree-sitter-c`         | `.c`, `.h` |
| C++        | `tree-sitter-cpp`       | `.cpp`, `.cc`, `.cxx`, `.hpp`, `.hxx` |
| JavaScript | `tree-sitter-javascript`| `.js`, `.mjs`, `.cjs` |

---

## Architecture Overview

1. **Parsing & Detection (`backend/parsers/`)**: Automatic language detection via manual selection, file extension, or content heuristics, followed by AST (Python) or Tree-sitter CST (Java, C, C++, JavaScript) extraction.
2. **Static & Algorithmic Analysis (`backend/analyzers/`)**: Extracts functions, classes, methods, parameters, loops, conditional branches, return paths, cyclomatic complexity, nesting depth, and algorithmic patterns (recursion, backtracking, DP, bit manipulation, tree/graph traversal, sorting/searching) to score comment priority.
3. **Local AI Generation (`backend/ai/`)**: Sends source code and structural metadata to local `qwen2.5-coder:3b` via Ollama (`http://localhost:11434`), requesting structured JSON comment locations rather than a full code rewrite.
4. **Redundancy Filtering (`backend/analyzers/redundancy_detector.py`)**: Removes syntax-restating comments (e.g. `# Increment i`) while preserving explanations of algorithmic intent, invariants, edge cases, recursion, and termination.
5. **Code Integrity Validation (`backend/validators/`)**:
   - **Python**: Parses both original and generated source with `ast`, compares executable token streams excluding comments/whitespace (and separately handles approved docstring additions, which alter `__doc__` metadata), and verifies AST structural equivalence.
   - **Java / C / C++ / JavaScript**: Parses both versions with Tree-sitter, rejects parse errors, and compares normalized executable token streams (identifiers, operators, literals, and statements) after excluding comment nodes.
   - *Note*: Structural AST/CST and token-stream checks provide strong protection against unintended code changes without claiming mathematical proof of identical runtime semantics.

---

## Installation & Setup

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Install Ollama and Download `qwen2.5-coder:3b` Separately

JOVAC Studio never downloads AI weights automatically at startup. Install [Ollama](https://ollama.com/) and pull the default model manually:

```bash
ollama pull qwen2.5-coder:3b
```

Ensure the local Ollama server is running:

```bash
ollama serve
```

### 3. Configuration (Optional)

Copy `.env.example` to `.env` if you need custom ports or timeouts:

```env
FLASK_HOST=127.0.0.1
FLASK_PORT=5000
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5-coder:3b
```

---

## Running JOVAC Studio

### Option A: Python CLI

```bash
python run.py
```

Then open `http://127.0.0.1:5000` in your browser.

### Option B: Windows Launcher

Double-click `START_PROJECT.bat`.

---

## REST API Endpoints

- `GET /api/health` — Backend health, supported languages, and comment styles.
- `GET /api/model-status` — Checks local Ollama connectivity and `qwen2.5-coder:3b` availability.
- `POST /api/analyze` — Runs language detection, AST/CST parsing, complexity analysis, and comment-need scoring.
- `POST /api/generate-comments` — Runs analysis, local AI comment suggestion, redundancy filtering, safe insertion, and integrity validation.
- `POST /api/validate` — Validates syntax and executable token/AST integrity between original and generated code.

---

## Running Tests

```bash
pytest -v
```
