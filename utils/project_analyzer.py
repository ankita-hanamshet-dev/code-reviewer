"""
Multi-file orchestration for the "scan a project" flow (used by the CLI's
`scan` command and the Gradio UI's Project Scan tab): runs the review
pipeline over every file the scanner finds and rolls the results up into a
single project-level report.
"""
from collections import Counter
from typing import Callable, Optional

from graph import run_review
from utils.repo_scanner import scan_repo

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}

ProgressCallback = Optional[Callable[[float, str], None]]


def analyze_local_folder(root: str, progress_cb: ProgressCallback = None, max_files: int = 20) -> dict:
    files = list(scan_repo(root, max_files=max_files))
    total = len(files)

    per_file = []
    language_counts = Counter()
    severity_counts = Counter()
    all_findings = []

    for i, (code, filepath) in enumerate(files):
        if progress_cb:
            progress_cb(i / total if total else 0, f"[{i + 1}/{total}] Reviewing {filepath}")

        report = run_review(code, filename=filepath, repo_path=root)
        summary = report.get("summary", {})
        language = report.get("language", "Unknown")

        language_counts[language] += 1
        for sev in ("critical", "high", "medium", "low"):
            severity_counts[sev] += summary.get(sev, 0)

        for finding in report.get("findings", []):
            finding = {**finding, "file": finding.get("file") or filepath}
            all_findings.append(finding)

        per_file.append({
            "filename": filepath,
            "language": language,
            "score": summary.get("score", 0),
            "findings_count": summary.get("total", 0),
        })

    if progress_cb:
        progress_cb(1.0, f"Done - {total} files reviewed")

    per_file.sort(key=lambda r: r["score"])
    project_score = round(sum(r["score"] for r in per_file) / len(per_file)) if per_file else 100

    top_critical = sorted(
        all_findings,
        key=lambda f: (SEVERITY_ORDER.get(f.get("severity", "low"), 3), -(f.get("confidence") or 0)),
    )[:15]

    return {
        "files_analyzed": total,
        "language_distribution": dict(language_counts),
        "project_score": project_score,
        "summary": {
            "total": sum(severity_counts.values()),
            "critical": severity_counts["critical"],
            "high": severity_counts["high"],
            "medium": severity_counts["medium"],
            "low": severity_counts["low"],
        },
        "per_file": per_file,
        "top_critical_findings": top_critical,
    }
