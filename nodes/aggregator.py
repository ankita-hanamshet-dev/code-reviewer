"""
Merges findings from all four specialist agents, deduplicates near-identical
findings (same line + category), and sorts by severity.
"""
from typing import Dict, List

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}

SOURCE_KEYS = ("bug_findings", "security_findings", "style_findings", "improvements")


def _dedup_key(finding: dict):
    return (finding.get("line"), finding.get("category"))


def _dedup_and_sort(findings: List[dict]) -> List[dict]:
    best: Dict[tuple, dict] = {}
    for f in findings:
        key = _dedup_key(f)
        current = best.get(key)
        if current is None or (f.get("confidence") or 0) > (current.get("confidence") or 0):
            best[key] = f

    result = list(best.values())
    result.sort(key=lambda f: (
        SEVERITY_ORDER.get(f.get("severity", "low"), 3),
        -(f.get("confidence") or 0),
    ))
    return result


def aggregator_node(state: dict) -> dict:
    # A second pass (after the refiner loops back) re-aggregates the
    # already-refined list; otherwise build from the raw per-agent lists.
    if state.get("refined_findings"):
        findings = list(state["refined_findings"])
    else:
        findings = []
        for key in SOURCE_KEYS:
            findings.extend(state.get(key, []))

    return {"all_findings": _dedup_and_sort(findings)}
