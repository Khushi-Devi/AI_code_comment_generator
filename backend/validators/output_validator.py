from typing import Dict, Any, Tuple
from backend.validators.syntax_validator import SyntaxValidator
from backend.validators.integrity_validator import IntegrityValidator
from backend.analyzers.redundancy_detector import RedundancyDetector

class OutputValidator:
    def __init__(self):
        self.syntax_validator = SyntaxValidator()
        self.integrity_validator = IntegrityValidator()
        self.redundancy_detector = RedundancyDetector()

    def validate_and_filter(self, original_code: str, generated_code: str, language: str = "python") -> Dict[str, Any]:
        # 1. Clean markdown code fences if present
        clean_code = self._strip_markdown_fences(generated_code)

        # 2. Syntax Validation
        syn_ok, syn_err = self.syntax_validator.validate(clean_code, language)
        if not syn_ok:
            return {
                "is_valid": False,
                "syntax_valid": False,
                "integrity_valid": False,
                "error": f"Syntax validation failed: {syn_err}",
                "cleaned_code": original_code
            }

        # 3. Integrity Validation
        int_ok, int_err = self.integrity_validator.validate_integrity(original_code, clean_code, language)
        if not int_ok:
            return {
                "is_valid": False,
                "syntax_valid": True,
                "integrity_valid": False,
                "error": f"Integrity validation failed: {int_err}",
                "cleaned_code": original_code
            }

        # 4. Redundancy Filtering
        filtered_code = clean_code
        if language == "python":
            candidate = self.redundancy_detector.filter_comments(clean_code)
            if self.syntax_validator.validate(candidate, language)[0] and self.integrity_validator.validate_integrity(original_code, candidate, language)[0]:
                filtered_code = candidate

        return {
            "is_valid": True,
            "syntax_valid": True,
            "integrity_valid": True,
            "error": None,
            "cleaned_code": filtered_code
        }

    def _strip_markdown_fences(self, code: str) -> str:
        lines = code.strip().splitlines()
        if len(lines) >= 2:
            if lines[0].strip().startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip().startswith("```"):
                lines = lines[:-1]
        return "\n".join(lines).strip()
