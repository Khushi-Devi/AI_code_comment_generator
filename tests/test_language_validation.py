import unittest
import importlib.util
from backend.parsers.detect import detect
from backend.validators.integrity_validator import IntegrityValidator
from backend.parsers.parser_factory import ParserFactory
from backend.validators.output_validator import OutputValidator
from pathlib import Path

GRAMMARS = all(importlib.util.find_spec(m) for m in ("tree_sitter","tree_sitter_java","tree_sitter_c","tree_sitter_cpp","tree_sitter_javascript"))
SAMPLES = {
 "python":"a = int(input())\nb = int(input())\nprint(a + b)",
 "java":"import java.util.Scanner;\npublic class Main { public static void main(String[] args) { Scanner sc = new Scanner(System.in); int a = sc.nextInt(); int b = sc.nextInt(); System.out.println(a + b); sc.close(); } }",
 "c":"#include <stdio.h>\nint main(void) { printf(\"Hello\"); return 0; }",
 "cpp":"#include <iostream>\nint main() { std::cout << 42; return 0; }",
 "javascript":"const add = (a,b) => a+b; console.log(add(2,3));"
}
class TestLanguageValidation(unittest.TestCase):
    def test_python_integrity_rejects_changed_operator(self):
        self.assertFalse(IntegrityValidator().validate_integrity("x = a + b","x = a - b")[0])
    def test_python_invalid_output_retains_original(self):
        result=OutputValidator().validate_and_filter("x = 1","x = 2")
        self.assertFalse(result["is_valid"])
        self.assertEqual(result["cleaned_code"],"x = 1")
    def test_frontend_is_automatic(self):
        html=(Path(__file__).resolve().parents[1]/"frontend/index.html").read_text(encoding="utf-8")
        self.assertIn('id="language-select" value="auto"',html)
        self.assertNotIn('<select id="language-select"',html)
    @unittest.skipUnless(GRAMMARS,"Tree-sitter dependencies unavailable")
    def test_detect_all_languages(self):
        for lang, code in SAMPLES.items():
            with self.subTest(language=lang):
                self.assertEqual(detect(code)["language"],lang)
                self.assertTrue(ParserFactory.get_parser(lang).parse(code)["success"])
    @unittest.skipUnless(GRAMMARS,"Tree-sitter dependencies unavailable")
    def test_python_not_java(self):
        self.assertFalse(ParserFactory.get_parser("java").parse(SAMPLES["python"])["success"])
    @unittest.skipUnless(GRAMMARS,"Tree-sitter dependencies unavailable")
    def test_java_comment_integrity(self):
        code=SAMPLES["java"]
        self.assertTrue(IntegrityValidator().validate_integrity(code,"// Program entry point\n"+code,"java")[0])
        self.assertFalse(IntegrityValidator().validate_integrity(code,code.replace("a + b","a - b"),"java")[0])
    @unittest.skipUnless(GRAMMARS and importlib.util.find_spec("flask") and importlib.util.find_spec("flask_cors"),"Flask or grammars unavailable")
    def test_auto_api(self):
        from backend.app import create_app
        client=create_app().test_client()
        for lang,code in SAMPLES.items():
            with self.subTest(language=lang):
                response=client.post("/api/analyze",json={"code":code,"language":"auto"})
                self.assertEqual(response.status_code,200)
                self.assertEqual(response.get_json()["language"],lang)
