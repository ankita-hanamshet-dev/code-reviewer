"""
Walks a local directory and yields (code, filepath) pairs for every
recognized source file, skipping dependency/build/VCS directories.
"""
import os
from typing import Iterator, Tuple

from language_detector import EXTENSION_MAP

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv", "venv",
    "env", "dist", "build", ".next", ".cache", "vendor", "target",
    ".pytest_cache", ".mypy_cache", "site-packages", "egg-info",
}

MAX_FILE_BYTES = 500_000  # skip generated/vendored files that blow the context budget


def scan_repo(root: str, max_files: int = 20) -> Iterator[Tuple[str, str]]:
    count = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))

        for filename in sorted(filenames):
            if count >= max_files:
                return

            ext = os.path.splitext(filename)[1].lower()
            if ext not in EXTENSION_MAP:
                continue

            filepath = os.path.join(dirpath, filename)
            try:
                if os.path.getsize(filepath) > MAX_FILE_BYTES:
                    continue
                with open(filepath, encoding="utf-8", errors="replace") as f:
                    code = f.read()
            except OSError:
                continue

            if not code.strip():
                continue

            yield code, filepath
            count += 1
