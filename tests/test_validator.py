import unittest
from backend.validators.output_validator import OutputValidator
from backend.analyzers.redundancy_detector import RedundancyDetector

class TestValidator(unittest.TestCase):
    def setUp(self):
        self.validator = OutputValidator()
        self.redundancy = RedundancyDetector()

    def test_syntax_validation_pass(self):
        orig = "def foo(a):\n    return a * 2"
        gen = "# Multiplies input\ndef foo(a):\n    return a * 2"
        res = self.validator.validate_and_filter(orig, gen, "python")
        self.assertTrue(res["is_valid"])

    def test_syntax_validation_fail(self):
        orig = "def foo(a):\n    return a * 2"
        gen = "def foo(a):\n    return a *"
        res = self.validator.validate_and_filter(orig, gen, "python")
        self.assertFalse(res["is_valid"])
        self.assertIn("Syntax validation failed", res["error"])

    def test_integrity_validation_function_renamed(self):
        orig = "def foo(a):\n    return a * 2"
        gen = "def bar(a):\n    return a * 2"
        res = self.validator.validate_and_filter(orig, gen, "python")
        self.assertFalse(res["is_valid"])
        self.assertIn("Integrity validation failed", res["error"])

    def test_redundancy_filter(self):
        code_with_redundant = """# Increment i
# Loop through items
# Process logic
def process(items):
    # Return items
    return items"""
        filtered = self.redundancy.filter_comments(code_with_redundant)
        self.assertNotIn("# Increment i", filtered)
        self.assertNotIn("# Loop through items", filtered)
        self.assertNotIn("# Return items", filtered)
        self.assertIn("# Process logic", filtered)

if __name__ == "__main__":
    unittest.main()
