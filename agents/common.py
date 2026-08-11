"""
Shared LLM-invocation plumbing used by all four specialist agents: chunked
prompting, JSON parsing, line-number offsetting, and per-agent error
tracking. Each agent module only supplies its own system prompt and the
state key its findings should land in.
"""
import json
from typing import List, Optional

from langchain_core.messages import SystemMessage, HumanMessage

from llm_client import get_llm
from nodes.preprocessor import chunk_start_line

VALID_SEVERITIES = {"critical", "high", "medium", "low"}

RESPONSE_FORMAT_INSTRUCTIONS = (
    'Respond with JSON only, no prose: {"findings": [{"line": int, "end_line": int|null, '
    '"severity": "critical"|"high"|"medium"|"low", "message": str, "suggestion": str, '
    '"code_snippet": str|null, "confidence": float}]}. Line numbers must be relative to '
    'the numbered snippet below (it starts at 1). If there are no issues, return {"findings": []}.'
)


def run_agent(state: dict, *, state_key: str, category: str, agent_name: str, system_prompt: str) -> dict:
    chunks = state.get("chunks") or ([state["cleaned_code"]] if state.get("cleaned_code") else [])
    language = state.get("language", "Unknown")
    filename = state.get("filename")

    findings = []
    errors = []
    llm = get_llm()

    for idx, chunk in enumerate(chunks):
        if not chunk.strip():
            continue
        offset = chunk_start_line(idx) - 1
        try:
            messages = [
                SystemMessage(content=f"{system_prompt.format(language=language)}\n\n{RESPONSE_FORMAT_INSTRUCTIONS}"),
                HumanMessage(content=_build_user_prompt(chunk, filename)),
            ]
            raw = llm.invoke(messages)
            parsed = json.loads(_extract_json(raw.content))
            for item in parsed.get("findings", []):
                findings.append(_normalize_finding(item, category, filename, offset))
        except Exception as exc:
            errors.append(f"{agent_name}: {exc}")

    return {state_key: findings, "agent_errors": errors}


def _build_user_prompt(chunk: str, filename: Optional[str]) -> str:
    numbered = "\n".join(f"{i + 1}: {line}" for i, line in enumerate(chunk.splitlines()))
    header = f"File: {filename}\n" if filename else ""
    return f"{header}Code to review:\n{numbered}"


def _normalize_finding(item: dict, category: str, filename: Optional[str], offset: int) -> dict:
    line = item.get("line")
    end_line = item.get("end_line")
    severity = item.get("severity")
    if severity not in VALID_SEVERITIES:
        severity = "low"
    try:
        confidence = float(item.get("confidence", 0.7))
    except (TypeError, ValueError):
        confidence = 0.7

    return {
        "line": (line + offset) if isinstance(line, int) else None,
        "end_line": (end_line + offset) if isinstance(end_line, int) else None,
        "file": filename,
        "category": category,
        "severity": severity,
        "message": str(item.get("message", "")).strip(),
        "suggestion": str(item.get("suggestion", "")).strip(),
        "code_snippet": item.get("code_snippet"),
        "confidence": max(0.0, min(1.0, confidence)),
    }


def _extract_json(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
    return text.strip()
