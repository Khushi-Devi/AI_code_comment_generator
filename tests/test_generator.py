import unittest
from unittest.mock import patch, MagicMock
from backend.ai.prompt_builder import PromptBuilder
from backend.ai.comment_generator import CommentGenerator

class TestGenerator(unittest.TestCase):
    def setUp(self):
        self.prompt_builder = PromptBuilder()
        self.generator = CommentGenerator()

    def test_prompt_construction(self):
        analysis = {
            "functions": [{"name": "foo", "params": ["x"]}],
            "loops": [],
            "conditions": [],
            "complexity": {"cyclomatic_complexity": 1, "rating": "Low"},
            "comment_targets": []
        }
        prompt = self.prompt_builder.build_prompt("def foo(x): pass", "python", analysis, "docstring")
        self.assertIn("def foo(x): pass", prompt)
        self.assertIn("STYLE: Docstring", prompt)
        self.assertIn("STRICT OUTPUT REQUIREMENT", prompt)

    @patch("backend.ai.ollama_client.OllamaClient.check_health")
    @patch("backend.ai.ollama_client.OllamaClient.generate")
    def test_generator_with_mock_ollama(self, mock_generate, mock_health):
        mock_health.return_value = {"ollama": True, "model": "qwen2.5-coder:3b", "model_available": True}
        
        sample_ai_response = """# Return max value in list
def find_max(numbers):
    if not numbers:
        return None
    max_val = numbers[0]
    for n in numbers[1:]:
        if n > max_val:
            max_val = n
    return max_val"""

        mock_generate.return_value = (True, sample_ai_response)

        code = "def find_max(numbers):\n    if not numbers:\n        return None\n    max_val = numbers[0]\n    for n in numbers[1:]:\n        if n > max_val:\n            max_val = n\n    return max_val"

        result = self.generator.generate_comments(code, "python", "detailed")
        self.assertTrue(result["success"])
        self.assertIn("find_max", result["commented_code"])

if __name__ == "__main__":
    unittest.main()
