"""Combined output validation orchestrator."""

from __future__ import annotations

from backend.models.schemas import ValidationCheck, ValidationResult
from backend.parsers.detect import normalize_language
from backend.validators.integrity_validator import IntegrityValidator
from backend.validators.syntax_validator import SyntaxValidator


class OutputValidator:
    """Runs syntax validation and executable-code integrity validation."""

    def __init__(self) -> None:
        self._syntax_validator = SyntaxValidator()
        self._integrity_validator = IntegrityValidator()

    def validate(
        self,
        original_code: str,
        generated_code: str,
        language: str,
        allow_docstrings: bool = False,
    ) -> ValidationResult:
        canonical = normalize_language(language) or language
        checks: list[ValidationCheck] = []
        errors: list[str] = []
        warnings: list[str] = []

        if not isinstance(original_code, str) or not original_code.strip():
            return ValidationResult(
                valid=False,
                syntax_valid=False,
                integrity_valid=False,
                language=canonical,
                checks=[ValidationCheck("non_empty_input", False, "Original code is empty.")],
                errors=["Original source code cannot be empty."],
            )

        if not isinstance(generated_code, str) or not generated_code.strip():
            return ValidationResult(
                valid=False,
                syntax_valid=False,
                integrity_valid=False,
                language=canonical,
                checks=[ValidationCheck("non_empty_output", False, "Generated code is empty.")],
                errors=["Generated source code cannot be empty."],
            )

        orig_syntax_ok, orig_syntax_errors = self._syntax_validator.validate(original_code, canonical)
        gen_syntax_ok, gen_syntax_errors = self._syntax_validator.validate(generated_code, canonical)

        if not orig_syntax_ok:
            errors.extend(
                f"Original syntax error (line {e.line}:{e.column}): {e.message}"
                for e in orig_syntax_errors
            )
        if not gen_syntax_ok:
            errors.extend(
                f"Generated syntax error (line {e.line}:{e.column}): {e.message}"
                for e in gen_syntax_errors
            )

        syntax_valid = orig_syntax_ok and gen_syntax_ok
        checks.append(
            ValidationCheck(
                "syntax_validation",
                syntax_valid,
                "Original and generated sources are syntactically valid."
                if syntax_valid
                else "Syntax validation failed.",
            )
        )

        if not syntax_valid:
            return ValidationResult(
                valid=False,
                syntax_valid=False,
                integrity_valid=False,
                language=canonical,
                checks=checks,
                errors=errors,
                warnings=warnings,
            )

        integrity = self._integrity_validator.validate(
            original_code=original_code,
            generated_code=generated_code,
            language=canonical,
            allow_docstrings=allow_docstrings,
        )
        checks.extend(integrity.checks)
        errors.extend(integrity.errors)
        warnings.extend(integrity.warnings)

        return ValidationResult(
            valid=syntax_valid and integrity.valid,
            syntax_valid=syntax_valid,
            integrity_valid=integrity.valid,
            language=canonical,
            checks=checks,
            errors=errors,
            warnings=warnings,
            original_token_count=integrity.original_token_count,
            generated_token_count=integrity.generated_token_count,
        )
