"""Tests for Ollama client error handling and mocked CommentGenerator pipeline."""

import json
from unittest.mock import MagicMock, patch

import pytest
import requests

from backend.ai.comment_generator import (
    AIResponseParseError,
    CommentGenerator,
    IntegrityValidationError,
)
from backend.ai.ollama_client import (
    OllamaClient,
    OllamaConnectionError,
    OllamaModelMissingError,
    OllamaTimeoutError,
)
from tests.conftest import BINARY_SEARCH_PY, JAVA_CLASS


def test_ollama_status_checks_exact_model():
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"models": [{"name": "llama3:8b"}]}

    with patch("backend.ai.ollama_client.requests.get", return_value=mock_resp):
        status = OllamaClient(model="qwen2.5-coder:3b").check_status()
        assert status["ollama_reachable"] is True
        assert status["model_available"] is False
        assert "ollama pull qwen2.5-coder:3b" in status["error"]


def test_ollama_connection_missing_model_and_timeout_errors():
    client = OllamaClient(model="qwen2.5-coder:3b")

    with patch("backend.ai.ollama_client.requests.get", side_effect=requests.ConnectionError("refused")):
        with pytest.raises(OllamaConnectionError):
            client.generate("sys", "user")

    tags_ok = MagicMock()
    tags_ok.status_code = 200
    tags_ok.json.return_value = {"models": [{"name": "other-model:latest"}]}
    with patch("backend.ai.ollama_client.requests.get", return_value=tags_ok):
        with pytest.raises(OllamaModelMissingError):
            client.generate("sys", "user")

    tags_ready = MagicMock()
    tags_ready.status_code = 200
    tags_ready.json.return_value = {"models": [{"name": "qwen2.5-coder:3b"}]}
    with patch("backend.ai.ollama_client.requests.get", return_value=tags_ready), patch(
        "backend.ai.ollama_client.requests.post", side_effect=requests.Timeout("timed out")
    ):
        with pytest.raises(OllamaTimeoutError):
            client.generate("sys", "user")


def test_comment_generator_end_to_end_with_mocked_ollama():
    ai_payload = {
        "comments": [
            {
                "line": 4,
                "target": "while",
                "type": "inline",
                "text": "Continue narrowing bounds while search space is non-empty",
                "reason": "Loop termination invariant",
            },
            {
                "line": 5,
                "target": "mid",
                "type": "inline",
                "text": "Compute midpoint safely to prevent overflow",
                "reason": "Overflow prevention",
            },
            {
                "line": 2,
                "target": "left",
                "type": "inline",
                "text": "Initialize left to 0",
                "reason": "Redundant restatement test",
            },
        ]
    }
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.return_value = json.dumps(ai_payload)

    generator = CommentGenerator(ollama_client=mock_client)
    res = generator.generate(BINARY_SEARCH_PY, filename="binary_search.py", style="short")

    assert res["language"] == "python"
    assert res["validation"]["valid"] is True
    assert res["suggestions_applied"] == 2
    assert len(res["rejected_redundant"]) == 1
    assert "# Continue narrowing bounds" in res["commented_code"]
    assert "Initialize left to 0" not in res["commented_code"]


def test_comment_generator_docstring_mode_for_python_and_java():
    py_ai = {
        "comments": [
            {
                "line": 1,
                "target": "binary_search",
                "type": "docstring",
                "text": "Return index of target in sorted nums, or -1 if absent.",
                "reason": "Function documentation",
            }
        ]
    }
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.return_value = json.dumps(py_ai)

    generator = CommentGenerator(ollama_client=mock_client)
    py_res = generator.generate(BINARY_SEARCH_PY, filename="binary_search.py", style="docstring")
    assert py_res["validation"]["valid"] is True
    assert '"""Return index of target' in py_res["commented_code"]

    java_ai = {
        "comments": [
            {
                "line": 8,
                "target": "maxDepth",
                "type": "docstring",
                "text": "Compute maximum depth of the binary tree recursively.",
                "reason": "Method documentation",
            }
        ]
    }
    mock_client.generate.return_value = json.dumps(java_ai)
    java_res = generator.generate(JAVA_CLASS, filename="BinaryTree.java", style="docstring")
    assert java_res["validation"]["valid"] is True
    assert "/** Compute maximum depth" in java_res["commented_code"]


def test_comment_generator_rejects_malformed_ai_json_and_failed_validation():
    mock_client = MagicMock(spec=OllamaClient)
    mock_client.generate.return_value = "Not JSON at all"

    generator = CommentGenerator(ollama_client=mock_client)
    with pytest.raises(AIResponseParseError):
        generator.generate(BINARY_SEARCH_PY, explicit_language="python", style="short")

    # Simulate validator failure -> IntegrityValidationError must be raised
    mock_client.generate.return_value = json.dumps({"comments": []})
    failing_validator = MagicMock()
    failing_result = MagicMock()
    failing_result.valid = False
    failing_validator.validate.return_value = failing_result

    strict_gen = CommentGenerator(ollama_client=mock_client, validator=failing_validator)
    with pytest.raises(IntegrityValidationError):
        strict_gen.generate(BINARY_SEARCH_PY, explicit_language="python", style="short")
