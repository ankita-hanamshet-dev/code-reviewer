"""
Self-critique pass: asks the LLM to flag false positives / low-value
findings from the aggregated list before formatting. Bounded to
MAX_CRITIQUE_ROUNDS so a noisy first pass can be double-checked once
without risking an unbounded loop.
"""
import json

from langchain_core.messages import SystemMessage, HumanMessage

from llm_client import get_llm

MAX_CRITIQUE_ROUNDS = 2

SYSTEM_PROMPT = """You are a meticulous tech lead double-checking a junior reviewer's \
code-review comments before they go out. You will be given a numbered list of findings. \
Identify any that are false positives, duplicates in spirit, or too speculative to act on \
(e.g. contradicted by context you can see elsewhere in the snippet). Respond with JSON only: \
{"false_positive_indices": [int, ...]}. If every finding looks legitimate, return an empty list."""


def _build_user_prompt(findings: list, code: str) -> str:
    numbered = "\n".join(
        f"{i}. [{f.get('severity')}/{f.get('category')}] L{f.get('line')}: {f.get('message')}"
        for i, f in enumerate(findings)
    )
    return f"Code under review:\n```\n{code}\n```\n\nFindings:\n{numbered}"


def refiner_node(state: dict) -> dict:
    findings = state.get("all_findings", [])
    round_num = state.get("critique_rounds", 0) + 1
    errors = list(state.get("agent_errors", []))

    if not findings:
        return {"refined_findings": findings, "critique_rounds": round_num, "agent_errors": errors}

    try:
        llm = get_llm()
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=_build_user_prompt(findings, state.get("cleaned_code", ""))),
        ]
        raw = llm.invoke(messages)
        parsed = json.loads(_extract_json(raw.content))
        drop = set(parsed.get("false_positive_indices", []))
        refined = [f for i, f in enumerate(findings) if i not in drop]
    except Exception as exc:
        msg = f"refiner: {exc}"
        if msg not in errors:
            errors.append(msg)
        refined = findings

    return {"refined_findings": refined, "critique_rounds": round_num, "agent_errors": errors}


def _extract_json(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
    return text.strip()


def should_retry(state: dict) -> str:
    """Conditional edge after the refiner: loop back through the aggregator
    for a second critique round only if the first pass removed a large
    fraction of findings (signal that the list was noisy), and we haven't
    already hit the round cap."""
    rounds = state.get("critique_rounds", 0)
    if rounds >= MAX_CRITIQUE_ROUNDS:
        return "formatter"

    original = state.get("all_findings", [])
    refined = state.get("refined_findings", [])
    if not original:
        return "formatter"

    removed_ratio = 1 - (len(refined) / len(original))
    return "aggregator" if removed_ratio > 0.3 else "formatter"
