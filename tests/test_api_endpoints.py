"""Flask REST API endpoint tests."""

import json
from unittest.mock import MagicMock, patch

from backend.ai.ollama_client import OllamaConnectionError, OllamaModelMissingError
from tests.conftest import BINARY_SEARCH_PY, JAVA_CLASS


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "ok"
    assert set(data["supported_languages"]) == {"python", "java", "c", "cpp", "javascript"}


def test_model_status_endpoint(client):
    with patch("backend.routes.health_routes.OllamaClient.check_status") as mock_status:
        mock_status.return_value = {
            "ollama_reachable": True,
            "model_available": True,
            "configured_model": "qwen2.5-coder:3b",
            "endpoint": "http://localhost:11434",
            "available_models": ["qwen2.5-coder:3b"],
            "pull_command": "ollama pull qwen2.5-coder:3b",
            "error": None,
        }
        resp = client.get("/api/model-status")
        assert resp.status_code == 200
        assert resp.get_json()["model_available"] is True


def test_analyze_endpoint_valid_and_error_cases(client):
    # Empty input
    resp_empty = client.post("/api/analyze", json={"code": "   "})
    assert resp_empty.status_code == 400

    # Unsupported language
    resp_unsup = client.post("/api/analyze", json={"code": "fn main(){}", "language": "rust"})
    assert resp_unsup.status_code == 400

    # Invalid syntax still returns structured analysis with syntax_valid=False
    resp_bad = client.post("/api/analyze", json={"code": "def x(:", "language": "python"})
    assert resp_bad.status_code == 200
    assert resp_bad.get_json()["syntax_valid"] is False

    # Valid Java analysis
    resp_java = client.post("/api/analyze", json={"code": JAVA_CLASS, "filename": "BinaryTree.java"})
    assert resp_java.status_code == 200
    data = resp_java.get_json()
    assert data["language"] == "java"
    assert data["syntax_valid"] is True


def test_validate_endpoint(client):
    resp_ok = client.post(
        "/api/validate",
        json={
            "original_code": BINARY_SEARCH_PY,
            "generated_code": "# Binary search helper\n" + BINARY_SEARCH_PY,
            "language": "python",
        },
    )
    assert resp_ok.status_code == 200
    assert resp_ok.get_json()["valid"] is True

    resp_bad = client.post(
        "/api/validate",
        json={
            "original_code": BINARY_SEARCH_PY,
            "generated_code": BINARY_SEARCH_PY.replace("return -1", "return 0"),
            "language": "python",
        },
    )
    assert resp_bad.status_code == 200
    assert resp_bad.get_json()["valid"] is False


def test_generate_comments_endpoint_success_and_failures(client):
    ai_json = json.dumps(
        {
            "comments": [
                {
                    "line": 4,
                    "target": "while",
                    "type": "inline",
                    "text": "Loop terminates once search bounds cross",
                    "reason": "Loop invariant",
                }
            ]
        }
    )

    with patch("backend.ai.ollama_client.OllamaClient.generate", return_value=ai_json):
        resp = client.post(
            "/api/generate-comments",
            json={"code": BINARY_SEARCH_PY, "filename": "binary_search.py", "style": "short"},
        )
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["validation"]["valid"] is True
        assert "# Loop terminates once search bounds cross" in body["commented_code"]

    with patch(
        "backend.ai.ollama_client.OllamaClient.generate",
        side_effect=OllamaConnectionError("Ollama not running"),
    ):
        resp_conn = client.post(
            "/api/generate-comments",
            json={"code": BINARY_SEARCH_PY, "language": "python"},
        )
        assert resp_conn.status_code == 503
        assert resp_conn.get_json()["code"] == "OLLAMA_UNREACHABLE"

    with patch(
        "backend.ai.ollama_client.OllamaClient.generate",
        side_effect=OllamaModelMissingError("Model missing"),
    ):
        resp_missing = client.post(
            "/api/generate-comments",
            json={"code": BINARY_SEARCH_PY, "language": "python"},
        )
        assert resp_missing.status_code == 424
        assert resp_missing.get_json()["code"] == "MODEL_MISSING"
