"""
Loads code from a github.com blob or tree URL via the GitHub REST API, so
`main.py review <github-url>` doesn't require a local git clone. Optional -
only used from the CLI when the target starts with https://github.com.
"""
import base64
import os
import re
from typing import Iterator, List, Tuple

import httpx

from language_detector import EXTENSION_MAP

BLOB_RE = re.compile(r"^https://github\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.+)$")
TREE_RE = re.compile(r"^https://github\.com/([^/]+)/([^/]+)(?:/tree/([^/]+)(?:/(.*))?)?/?$")


def _headers() -> dict:
    token = os.getenv("GITHUB_TOKEN")
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def load_from_url(url: str, max_files: int = 5) -> List[Tuple[str, str]]:
    blob_match = BLOB_RE.match(url)
    if blob_match:
        owner, repo, ref, path = blob_match.groups()
        return [_fetch_file(owner, repo, ref, path)]

    tree_match = TREE_RE.match(url)
    if tree_match:
        owner, repo, ref, path = tree_match.groups()
        ref = ref or "main"
        path = path or ""
        return list(_walk_dir(owner, repo, ref, path, max_files))

    raise ValueError(f"Unrecognized GitHub URL format: {url}")


def _fetch_file(owner: str, repo: str, ref: str, path: str) -> Tuple[str, str]:
    api_url = f"https://api.github.com/repos/{owner}/{repo}/contents/{path}"
    with httpx.Client(headers=_headers(), timeout=30) as client:
        resp = client.get(api_url, params={"ref": ref})
        resp.raise_for_status()
        data = resp.json()
    content = base64.b64decode(data["content"]).decode("utf-8", errors="replace")
    return content, f"{owner}/{repo}/{path}"


def _walk_dir(owner: str, repo: str, ref: str, path: str, max_files: int) -> Iterator[Tuple[str, str]]:
    api_url = f"https://api.github.com/repos/{owner}/{repo}/contents/{path}".rstrip("/")
    count = 0
    with httpx.Client(headers=_headers(), timeout=30) as client:
        resp = client.get(api_url, params={"ref": ref})
        resp.raise_for_status()
        entries = resp.json()

        for entry in entries:
            if count >= max_files:
                return
            if entry["type"] == "file":
                ext = "." + entry["name"].rsplit(".", 1)[-1] if "." in entry["name"] else ""
                if ext.lower() not in EXTENSION_MAP:
                    continue
                file_resp = client.get(entry["url"])
                file_resp.raise_for_status()
                data = file_resp.json()
                content = base64.b64decode(data["content"]).decode("utf-8", errors="replace")
                yield content, f"{owner}/{repo}/{entry['path']}"
                count += 1
            elif entry["type"] == "dir":
                yield from _walk_dir(owner, repo, ref, entry["path"], max_files - count)
                count += 1  # conservative: avoid re-walking past max_files on return
