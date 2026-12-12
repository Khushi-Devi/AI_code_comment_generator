import requests
from typing import Dict, Any, Tuple
from backend.config import Config
from backend.utils.logger import get_logger

logger = get_logger("ollama_client")

class OllamaClient:
    def __init__(self, base_url: str = Config.OLLAMA_BASE_URL, model_name: str = Config.MODEL_NAME):
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name

    def check_health(self) -> Dict[str, Any]:
        """Check if Ollama server is running and model is available."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=3)
            if resp.status_code == 200:
                models_data = resp.json().get("models", [])
                model_names = [m.get("name") for m in models_data]
                # Check for exact or prefix match (e.g. qwen2.5-coder:3b or qwen2.5-coder:latest)
                model_available = any(
                    self.model_name == name
                    for name in model_names
                )
                return {
                    "ollama": True,
                    "model": self.model_name,
                    "model_available": model_available,
                    "available_models": model_names
                }
        except Exception as e:
            logger.warning(f"Ollama server health check failed: {e}")

        return {
            "ollama": False,
            "model": self.model_name,
            "model_available": False,
            "available_models": []
        }

    def generate(self, prompt: str, system_prompt: str = "") -> Tuple[bool, str]:
        """Send prompt to local Ollama API and return (success, response_text)."""
        url = f"{self.base_url}/api/generate"
        
        # Check available models first
        health = self.check_health()
        target_model = self.model_name
        available = health.get("available_models", [])

        if target_model not in available:
            return False, f"Required model '{target_model}' is missing. Run ollama pull {target_model}."

        payload = {
            "model": target_model,
            "prompt": prompt,
            "system": system_prompt,
            "stream": False,
            "options": {
                "temperature": 0.2,  # Low temperature for deterministic, accurate code generation
                "top_p": 0.95,
                "num_ctx": 4096,      # Compact context window for fast CPU inference
                "num_predict": 1536   # Limit max tokens generated for speed
            }
        }
        try:
            logger.info(f"Sending generation request to Ollama ({target_model})...")
            resp = requests.post(url, json=payload, timeout=180)
            if resp.status_code == 200:
                data = resp.json()
                response_text = data.get("response", "")
                return True, response_text
            else:
                error_msg = f"Ollama returned HTTP {resp.status_code}: {resp.text}"
                logger.error(error_msg)
                return False, error_msg
        except requests.exceptions.Timeout:
            err = "Ollama request timed out after 180 seconds. The model is running on CPU and needs a bit more processing time. Please try clicking Regenerate again!"
            logger.error(err)
            return False, err
        except requests.exceptions.ConnectionError:
            err = f"Could not connect to local Ollama server at {self.base_url}. Please ensure Ollama is running."
            logger.error(err)
            return False, err
        except Exception as e:
            err = f"Unexpected error connecting to Ollama: {str(e)}"
            logger.error(err)
            return False, err
