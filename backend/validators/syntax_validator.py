from backend.parsers.parser_factory import ParserFactory
class SyntaxValidator:
    def validate(self, code, language="python"):
        try:
            result = ParserFactory.get_parser(language).parse(code)
            return result["success"], result.get("parse_error")
        except (ValueError, ImportError) as exc:
            return False, str(exc)
