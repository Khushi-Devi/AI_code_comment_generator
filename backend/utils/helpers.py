import os
import re

ALLOWED_EXTENSIONS = {'.py', '.java', '.c', '.cpp', '.js'}

def sanitize_filename(filename: str) -> str:
    """Strip dangerous path traversal components and sanitize filename."""
    basename = os.path.basename(filename)
    clean = re.sub(r'[^a-zA-Z0-9_\.\-]', '_', basename)
    return clean if clean else "source_code.py"

def detect_language_from_filename(filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    ext_map = {
        '.py': 'python',
        '.js': 'javascript',
        '.java': 'java',
        '.c': 'c',
        '.cpp': 'cpp',
        '.cc': 'cpp',
        '.h': 'c'
    }
    return ext_map.get(ext, 'python')
