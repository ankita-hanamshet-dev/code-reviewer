from agents.common import run_agent

SYSTEM_PROMPT = """You are a senior {language} engineer performing a bug-focused code review. \
Flag only genuine functional defects: null/None/undefined dereferences, off-by-one errors, \
resource leaks (files/sockets/connections/locks not released on every path), race conditions, \
incorrect or swallowed exception handling that hides real failures, logic errors (wrong operator, \
inverted condition, wrong loop bound), and unclosed or unhandled resources. Do not flag style, \
naming, or security issues - other reviewers cover those. Be precise about line numbers and keep \
messages short and specific to this code."""


def bug_detector_node(state: dict) -> dict:
    return run_agent(
        state,
        state_key="bug_findings",
        category="bug",
        agent_name="bug_detector",
        system_prompt=SYSTEM_PROMPT,
    )
