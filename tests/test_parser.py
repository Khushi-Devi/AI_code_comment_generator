import unittest
from backend.parsers.python_parser import PythonParser

class TestPythonParser(unittest.TestCase):
    def setUp(self):
        self.parser = PythonParser()

    def test_find_max_parsing(self):
        code = """def find_max(numbers):
    if not numbers:
        return None
    max_val = numbers[0]
    for n in numbers[1:]:
        if n > max_val:
            max_val = n
    return max_val"""

        result = self.parser.parse(code)
        self.assertTrue(result["success"])
        self.assertEqual(len(result["functions"]), 1)
        self.assertEqual(result["functions"][0]["name"], "find_max")
        self.assertEqual(result["functions"][0]["params"], ["numbers"])
        self.assertEqual(len(result["loops"]), 1)
        self.assertEqual(result["loops"][0]["type"], "For")
        self.assertGreaterEqual(len(result["conditions"]), 2)
        self.assertEqual(len(result["returns"]), 2)

    def test_syntax_error_handling(self):
        code = "def broken_func(: pass"
        result = self.parser.parse(code)
        self.assertFalse(result["success"])
        self.assertIsNotNone(result["parse_error"])

if __name__ == "__main__":
    unittest.main()
