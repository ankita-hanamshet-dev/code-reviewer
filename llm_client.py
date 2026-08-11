"""
ChatModel factory - supports multiple LLM providers, selected at runtime via
LLM_PROVIDER so each user can plug in whichever key they actually have
(OpenAI, Azure OpenAI, Anthropic, or a custom/self-hosted OpenAI-compatible
endpoint such as a LiteLLM proxy). All four expose the same LangChain
BaseChatModel interface, so nothing downstream needs to know which one is
in use.
"""
import os
import httpx
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI, AzureChatOpenAI
from langchain_anthropic import ChatAnthropic

load_dotenv()

_client = None


def _build_http_client() -> httpx.Client:
    # Some internal/self-hosted gateways sit behind a private CA that isn't in
    # the system trust store. Verification is only ever disabled when the
    # operator explicitly opts in via env var - never by default, since that
    # would silently expose the API key to man-in-the-middle interception on
    # a public endpoint.
    skip_verify = os.getenv("LITELLM_INSECURE_SKIP_VERIFY", "false").lower() == "true"
    return httpx.Client(verify=not skip_verify)


def get_llm(temperature: float = 0.1):
    """Returns a process-wide cached client (reused across agent calls)."""
    global _client
    if _client is None:
        _client = _make_llm(temperature)
    return _client


def get_llm_fresh(temperature: float = 0.1):
    """Returns a new client instance, e.g. for a one-off call at a different temperature."""
    return _make_llm(temperature)


def _make_llm(temperature: float):
    provider = os.getenv("LLM_PROVIDER", "openai").lower()

    if provider == "openai":
        return ChatOpenAI(
            api_key=os.getenv("OPENAI_API_KEY", "dummy"),
            model=os.getenv("OPENAI_MODEL", "gpt-4o"),
            temperature=temperature,
            max_tokens=2048,
            timeout=60,
            http_client=_build_http_client(),
        )

    if provider == "azure":
        return AzureChatOpenAI(
            api_key=os.getenv("AZURE_OPENAI_API_KEY", "dummy"),
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT", ""),
            azure_deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT", ""),
            api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-06-01"),
            temperature=temperature,
            max_tokens=2048,
            timeout=60,
            http_client=_build_http_client(),
        )

    if provider == "anthropic":
        return ChatAnthropic(
            api_key=os.getenv("ANTHROPIC_API_KEY", "dummy"),
            model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5"),
            temperature=temperature,
            max_tokens=2048,
            timeout=60,
        )

    if provider == "custom":
        # Any other OpenAI-compatible endpoint: a LiteLLM proxy, an internal
        # gateway, etc.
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

    raise ValueError(
        f"Unknown LLM_PROVIDER '{provider}'. Expected one of: openai, azure, anthropic, custom."
    )
