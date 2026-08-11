"""
First pipeline stage: detects language, checks syntax (best-effort), and
splits the code into overlapping chunks so large files stay within each
agent's context window.
"""
import ast
from typing import List

from language_detector import detect_language

CHUNK_SIZE = 80
CHUNK_STEP = 70  # CHUNK_SIZE - 10 line overlap


def chunk_start_line(index: int) -> int:
    """1-based line number where chunk `index` starts in the original file."""
    return index * CHUNK_STEP + 1


def _chunk_lines(lines: List[str]) -> List[str]:
    if not lines:
        return []
    if len(lines) <= CHUNK_SIZE:
        return ["\n".join(lines)]

    chunks = []
    start = 0
    while start < len(lines):
        chunks.append("\n".join(lines[start:start + CHUNK_SIZE]))
        if start + CHUNK_SIZE >= len(lines):
            break
        start += CHUNK_STEP
    return chunks


def _check_syntax(code: str, language: str):
    """Best-effort syntax check. Only Python is validated without extra
    dependencies; other languages are assumed valid and left to the agents
    to flag structurally (keeps this dependency-free)."""
    if language != "Python":
        return True, None
    try:
        ast.parse(code)
        return True, None
    except SyntaxError as e:
        return False, f"{e.msg} (line {e.lineno})"


def preprocessor_node(state: dict) -> dict:
    raw_code = state.get("raw_code", "")
    filename = state.get("filename")

    language, language_family, framework_hints = detect_language(raw_code, filename)

    cleaned_code = "\n".join(line.rstrip() for line in raw_code.splitlines())
    syntax_valid, syntax_error = _check_syntax(raw_code, language)

    lines = cleaned_code.splitlines()
    chunks = _chunk_lines(lines)

    return {
        "language": language,
        "language_family": language_family,
        "framework_hints": framework_hints,
        "cleaned_code": cleaned_code,
        "syntax_valid": syntax_valid,
        "syntax_error": syntax_error,
        "chunks": chunks,
        "total_lines": len(lines),
    }
