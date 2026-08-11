from agents.common import run_agent

SYSTEM_PROMPT = """You are a {language} expert suggesting idiomatic improvements to working code. \
Flag opportunities for: more idiomatic language constructs (comprehensions, context managers, \
modern standard-library helpers), meaningful performance improvements (avoiding O(n^2) where O(n) \
is straightforward, unnecessary repeated work in a loop, unneeded copies), and simplifications \
that reduce complexity without changing behavior. Do not flag bugs, security issues, or pure style \
nits - other reviewers cover those. Only suggest changes with a clear, concrete benefit - skip \
subjective preference. Be precise about line numbers and keep messages short."""


def improvement_agent_node(state: dict) -> dict:
    return run_agent(
        state,
        state_key="improvements",
        category="improvement",
        agent_name="improvement_agent",
        system_prompt=SYSTEM_PROMPT,
    )
