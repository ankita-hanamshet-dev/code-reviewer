"""
ChatOpenAI factory - works against any OpenAI-compatible endpoint (OpenAI,
Azure OpenAI, a self-hosted LiteLLM proxy, or another internal gateway).
"""
import os
import httpx
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

_client: ChatOpenAI | None = None


def _build_http_client() -> httpx.Client:
    # Some internal/self-hosted gateways sit behind a private CA that isn't in
    # the system trust store. Verification is only ever disabled when the
    # operator explicitly opts in via env var - never by default, since that
    # would silently expose the API key to man-in-the-middle interception on
    # a public endpoint.
    skip_verify = os.getenv("LITELLM_INSECURE_SKIP_VERIFY", "false").lower() == "true"
    return httpx.Client(verify=not skip_verify)


def get_llm(temperature: float = 0.1) -> ChatOpenAI:
    """Returns a process-wide cached client (reused across agent calls)."""
    global _client
    if _client is None:
        _client = _make_llm(temperature)
    return _client


def get_llm_fresh(temperature: float = 0.1) -> ChatOpenAI:
    """Returns a new client instance, e.g. for a one-off call at a different temperature."""
    return _make_llm(temperature)


def _make_llm(temperature: float) -> ChatOpenAI:
    base_url = os.getenv("LITELLM_BASE_URL", "https://api.openai.com/v1")
    return ChatOpenAI(
        base_url=base_url,
        api_key=os.getenv("LITELLM_API_KEY", "dummy"),
        model=os.getenv("MODEL_NAME", "gpt-4o"),
        temperature=temperature,
        max_tokens=2048,
        timeout=60,
        http_client=_build_http_client(),
    )
