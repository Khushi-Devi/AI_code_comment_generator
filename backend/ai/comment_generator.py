from typing import Dict, Any
from backend.ai.ollama_client import OllamaClient
from backend.ai.prompt_builder import PromptBuilder
from backend.analyzers.ast_analyzer import ASTAnalyzer
from backend.validators.output_validator import OutputValidator
from backend.utils.logger import get_logger

logger = get_logger("comment_generator")

class CommentGenerator:
    def __init__(self):
        self.ollama_client = OllamaClient()
        self.prompt_builder = PromptBuilder()
        self.ast_analyzer = ASTAnalyzer()
        self.output_validator = OutputValidator()

    def generate_comments(self, source_code: str, language: str = "python", comment_style: str = "detailed") -> Dict[str, Any]:
        if not source_code or not source_code.strip():
            return {
                "success": False,
                "error": "Source code cannot be empty.",
                "commented_code": "",
                "analysis": {},
                "validation": {}
            }

        # Step 1: AST & Structural Analysis
        analysis = self.ast_analyzer.analyze_code(source_code, language)
        if not analysis.get("success", False):
            return {
                "success": False,
                "error": f"Failed to parse source code: {analysis.get('parse_error')}",
                "commented_code": source_code,
                "analysis": analysis,
                "validation": {"is_valid": False, "error": analysis.get("parse_error")}
            }

        # Step 2: Check Ollama connection
        health = self.ollama_client.check_health()
        if not health.get("ollama", False):
            return {
                "success": False,
                "error": f"Local Ollama server is unreachable at {self.ollama_client.base_url}. Please start Ollama.",
                "commented_code": source_code,
                "analysis": analysis,
                "validation": {"is_valid": False, "error": "Ollama service unavailable"}
            }

        # Step 3: Build Prompt
        prompt = self.prompt_builder.build_prompt(source_code, language, analysis, comment_style)
        system_prompt = self.prompt_builder.SYSTEM_PROMPT

        # Step 4: Query Ollama
        ok, raw_response = self.ollama_client.generate(prompt, system_prompt)
        if not ok:
            return {
                "success": False,
                "error": f"AI generation failed: {raw_response}",
                "commented_code": source_code,
                "analysis": analysis,
                "validation": {"is_valid": False, "error": raw_response}
            }

        # Step 5: Validate and filter output
        validation_result = self.output_validator.validate_and_filter(source_code, raw_response, language)
        
        if not validation_result.get("is_valid", False):
            logger.warning(f"Generated code failed validation: {validation_result.get('error')}")
            # Retry generation once with explicit instruction if validation failed
            retry_prompt = prompt + f"\n\nCRITICAL FIX: Your previous response was invalid: {validation_result.get('error')}. Return ONLY valid source code matching original syntax!"
            retry_ok, retry_response = self.ollama_client.generate(retry_prompt, system_prompt)
            if retry_ok:
                retry_validation = self.output_validator.validate_and_filter(source_code, retry_response, language)
                if retry_validation.get("is_valid", False):
                    validation_result = retry_validation

        final_code = (validation_result.get("cleaned_code") or source_code) if validation_result.get("is_valid") else source_code

        return {
            "success": validation_result.get("is_valid", False),
            "error": validation_result.get("error"),
            "commented_code": final_code,
            "analysis": analysis,
            "validation": validation_result
        }
