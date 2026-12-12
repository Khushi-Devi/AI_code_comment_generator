import unittest
from backend.analyzers.ast_analyzer import ASTAnalyzer

class TestASTAnalyzer(unittest.TestCase):
    def setUp(self):
        self.analyzer = ASTAnalyzer()

    def test_simple_function_complexity(self):
        code = """def add(a, b):
    return a + b"""
        res = self.analyzer.analyze_code(code, "python")
        self.assertTrue(res["success"])
        comp = res["complexity"]
        self.assertEqual(comp["cyclomatic_complexity"], 1)
        self.assertEqual(comp["rating"], "Low")

    def test_branching_and_loops(self):
        code = """def complex_calc(data):
    total = 0
    for x in data:
        if x > 0 and x % 2 == 0:
            total += x
        elif x < 0:
            total -= x
    return total"""
        res = self.analyzer.analyze_code(code, "python")
        self.assertTrue(res["success"])
        comp = res["complexity"]
        self.assertGreater(comp["cyclomatic_complexity"], 3)
        self.assertGreaterEqual(comp["max_nesting_depth"], 2)
        self.assertGreater(len(res["comment_targets"]), 0)

if __name__ == "__main__":
    unittest.main()
