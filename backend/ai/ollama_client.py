"""Local Ollama HTTP API client for Qwen2.5-Coder 3B."""

from __future__ import annotations

from typing import Any

import requests

from backend.config import settings


class OllamaError(RuntimeError):
    """Base error for local Ollama communication failures."""


class OllamaConnectionError(OllamaError):
    """Raised when Ollama is unreachable at the configured local endpoint."""


class OllamaModelMissingError(OllamaError):
    """Raised when the configured model is not available locally in Ollama."""


class OllamaTimeoutError(OllamaError):
    """Raised when a local inference call exceeds the configured timeout."""


class OllamaClient:
    """Client for Ollama's local REST API (no cloud fallback, no silent model substitution)."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout_seconds: int | None = None,
        health_timeout_seconds: int | None = None,
    ) -> None:
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.model = model or settings.ollama_model
        self.timeout_seconds = timeout_seconds or settings.ollama_timeout_seconds
        self.health_timeout_seconds = health_timeout_seconds or settings.ollama_health_timeout_seconds

    def check_status(self, model_override: str | None = None) -> dict[str, Any]:
        """Verify Ollama server connectivity and exact model availability."""
        target_model = (model_override or self.model).strip()
        pull_cmd = f"ollama pull {target_model}"

        try:
            resp = requests.get(
                f"{self.base_url}/api/tags",
                timeout=self.health_timeout_seconds,
            )
            resp.raise_for_status()
            payload = resp.json()
        except requests.ConnectionError:
            return {
                "ollama_reachable": False,
                "model_available": False,
                "configured_model": target_model,
                "endpoint": self.base_url,
                "available_models": [],
                "pull_command": pull_cmd,
                "error": (
                    f"Cannot connect to Ollama at {self.base_url}. "
                    "Ensure Ollama is installed and running (`ollama serve`)."
                ),
            }
        except requests.Timeout:
            return {
                "ollama_reachable": False,
                "model_available": False,
                "configured_model": target_model,
                "endpoint": self.base_url,
                "available_models": [],
                "pull_command": pull_cmd,
                "error": f"Timed out checking Ollama at {self.base_url}.",
            }
        except (requests.RequestException, ValueError) as exc:
            return {
                "ollama_reachable": False,
                "model_available": False,
                "configured_model": target_model,
                "endpoint": self.base_url,
                "available_models": [],
                "pull_command": pull_cmd,
                "error": f"Failed to query Ollama tags endpoint: {exc}",
            }

        raw_models = payload.get("models", []) if isinstance(payload, dict) else []
        available_models = [
            m.get("name") or m.get("model")
            for m in raw_models
            if isinstance(m, dict) and (m.get("name") or m.get("model"))
        ]
        model_available = target_model in available_models

        error = None
        if not model_available:
            error = (
                f"Model '{target_model}' is not installed in Ollama. "
                f"Download it separately with: {pull_cmd}"
            )

        return {
            "ollama_reachable": True,
            "model_available": model_available,
            "configured_model": target_model,
            "endpoint": self.base_url,
            "available_models": available_models,
            "pull_command": pull_cmd,
            "error": error,
        }

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        model_override: str | None = None,
        timeout_seconds: int | None = None,
    ) -> str:
        """Send a chat completion request to the local Ollama model and return raw text."""
        target_model = (model_override or self.model).strip()
        effective_timeout = timeout_seconds or self.timeout_seconds

        status = self.check_status(model_override=target_model)
        if not status["ollama_reachable"]:
            raise OllamaConnectionError(status["error"] or "Ollama is not running.")
        if not status["model_available"]:
            raise OllamaModelMissingError(status["error"] or f"Model '{target_model}' is missing.")

        body = {
            "model": target_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0.2,
                "num_predict": 1400,
            },
        }

        try:
            resp = requests.post(
                f"{self.base_url}/api/chat",
                json=body,
                timeout=effective_timeout,
            )
        except requests.ConnectionError as exc:
            raise OllamaConnectionError(
                f"Lost connection to Ollama at {self.base_url}: {exc}"
            ) from exc
        except requests.Timeout as exc:
            raise OllamaTimeoutError(
                f"Ollama generation timed out after {effective_timeout}s."
            ) from exc
        except requests.RequestException as exc:
            raise OllamaError(f"Ollama request failed: {exc}") from exc

        if resp.status_code == 404:
            raise OllamaModelMissingError(
                f"Model '{target_model}' not found in Ollama. Run: ollama pull {target_model}"
            )
        if resp.status_code >= 400:
            raise OllamaError(f"Ollama returned HTTP {resp.status_code}: {resp.text[:300]}")

        try:
            data = resp.json()
        except ValueError as exc:
            raise OllamaError("Ollama returned invalid JSON response.") from exc

        if isinstance(data, dict) and data.get("error"):
            err_msg = str(data["error"])
            if "not found" in err_msg.lower():
                raise OllamaModelMissingError(
                    f"Model '{target_model}' not found in Ollama. Run: ollama pull {target_model}"
                )
            raise OllamaError(f"Ollama error: {err_msg}")

        message = data.get("message") if isinstance(data, dict) else None
        content = message.get("content") if isinstance(message, dict) else data.get("response")
        if not isinstance(content, str) or not content.strip():
            raise OllamaError("Ollama returned an empty response.")
        return content.strip()
