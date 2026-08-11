"""
Final pipeline stage: builds the report dict consumed by the CLI, the
Gradio UI, and the project analyzer - score, per-severity summary, and the
flat findings list.
"""
SEVERITY_PENALTY = {"critical": 25, "high": 12, "medium": 5, "low": 2}


def _compute_score(counts: dict, total_lines: int) -> int:
    penalty = sum(SEVERITY_PENALTY[sev] * counts.get(sev, 0) for sev in SEVERITY_PENALTY)
    # Scale down the penalty for larger files so line-count alone doesn't
    # dominate the score - a 2000-line file isn't 10x worse than a 200-line
    # one just because it has 10x the surface area.
    scale = max(1.0, total_lines / 200)
    score = 100 - (penalty / scale)
    return max(0, min(100, round(score)))


def formatter_node(state: dict) -> dict:
    findings = state.get("refined_findings") or state.get("all_findings", [])
    agent_errors = state.get("agent_errors", [])
    syntax_valid = state.get("syntax_valid", True)

    counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for f in findings:
        sev = f.get("severity", "low")
        if sev in counts:
            counts[sev] += 1

    if not syntax_valid:
        score = 0
        analysis_status = "syntax_error"
    elif agent_errors and not findings:
        # All agents failed to reach the LLM - a clean-looking 100/100 here
        # would be misleading, not a real result.
        score = 0
        analysis_status = "error"
    else:
        score = _compute_score(counts, state.get("total_lines", 1) or 1)
        analysis_status = "partial" if agent_errors else "ok"

    summary = {
        "total": len(findings),
        "critical": counts["critical"],
        "high": counts["high"],
        "medium": counts["medium"],
        "low": counts["low"],
        "score": score,
    }

    final_report = {
        "language": state.get("language", "Unknown"),
        "framework_hints": state.get("framework_hints", []),
        "syntax_valid": syntax_valid,
        "syntax_error": state.get("syntax_error"),
        "analysis_status": analysis_status,
        "agent_errors": agent_errors,
        "summary": summary,
        "findings": findings,
    }
    return {"final_report": final_report}
