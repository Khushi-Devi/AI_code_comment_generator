import re
from typing import List

class RedundancyDetector:
    """
    Deterministic post-processing heuristic filter to suppress trivial,
    tautological, or redundant code comments that merely restate code syntax.
    """
    
    # Common redundant patterns (case-insensitive regex)
    REDUNDANT_PATTERNS = [
        r'^\s*#\s*increment\s+[a-zA-Z0-9_]+(?:\s+by\s+\d+)?\s*$',
        r'^\s*#\s*decrement\s+[a-zA-Z0-9_]+(?:\s+by\s+\d+)?\s*$',
        r'^\s*#\s*(?:set|initialize|assign)\s+[a-zA-Z0-9_]+\s+to\s+.*$',
        r'^\s*#\s*loop\s+(?:through|over)\s+.*$',
        r'^\s*#\s*return\s+[a-zA-Z0-9_.]+\s*$',
        r'^\s*#\s*(?:import|load)\s+.*$',
        r'^\s*#\s*(?:define|create)\s+function\s+.*$',
        r'^\s*#\s*end\s+of\s+.*$',
        r'^\s*#\s*check\s+if\s+[a-zA-Z0-9_]+\s+(?:is|==)\s+.*$',
        r'^\s*//\s*increment\s+.*$',
        r'^\s*//\s*return\s+.*$',
        r'^\s*//\s*loop\s+.*$',
        r'^\s*//\s*set\s+.*to.*$'
    ]

    def filter_comments(self, code: str) -> str:
        """
        Scans code line by line and removes comments matching redundant patterns.
        """
        lines = code.splitlines()
        filtered_lines = []

        for line in lines:
            if self._is_redundant_comment(line):
                continue
            filtered_lines.append(line)

        return "\n".join(filtered_lines)

    def _is_redundant_comment(self, line: str) -> bool:
        stripped = line.strip()
        if not (stripped.startswith("#") or stripped.startswith("//")):
            return False

        for pattern in self.REDUNDANT_PATTERNS:
            if re.match(pattern, stripped, re.IGNORECASE):
                return True

        return False
