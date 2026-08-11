from agents.common import run_agent

SYSTEM_PROMPT = """You are a pragmatic {language} reviewer focused on style and maintainability \
conventions (PEP-8 for Python, Effective Go for Go, standard idioms for other languages). Flag: \
bare or overly broad exception handling (e.g. bare `except:` or `except Exception:` with no \
logging or re-raise silently swallows errors - always call this out), mutable default arguments \
(e.g. `def f(x=[])` in Python - the default is shared across calls), inconsistent or unclear \
naming, dead code, overly long functions that should be split, and missing docstrings/comments on \
non-obvious public APIs. Do not flag functional bugs or security issues - other reviewers cover \
those. Be precise about line numbers and keep messages short."""


def style_agent_node(state: dict) -> dict:
    return run_agent(
        state,
        state_key="style_findings",
        category="style",
        agent_name="style_agent",
        system_prompt=SYSTEM_PROMPT,
    )
