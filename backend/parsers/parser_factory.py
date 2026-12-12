from backend.config import Config
from backend.parsers.python_parser import PythonParser
from backend.parsers.treesitter_parser import GenericLanguageParser

class ParserFactory:
    @staticmethod
    def get_parser(language):
        lang = Config.normalize_language(language)
        if lang == "python":
            return PythonParser()
        if Config.is_language_supported(lang):
            return GenericLanguageParser(lang)
        raise ValueError(f"Unsupported language: {lang}")
