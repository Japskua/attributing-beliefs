"""
Local LLM client for the Functional ToM Study.

Drives any OpenAI-compatible local inference server. Two backends are supported:

  omlx    oMLX - Apple Silicon MLX server, multi-model
          with LRU eviction, default port 8000, requires a bearer token stored in
          ~/.omlx/settings.json under auth.api_key.
  ollama  Ollama - default port 11434, ignores the bearer token.

The study's own runs use oMLX; Ollama is kept working so the experiments can be
reproduced on non-Apple hardware.
"""

import asyncio
import json
import os
from pathlib import Path
from typing import Any, Optional

import instructor
from openai import AsyncOpenAI

from src.clients.base import LLMClient, ModelConfig

# Per-backend connection defaults. Overridable via LOCAL_LLM_BASE_URL /
# LOCAL_LLM_API_KEY, which take precedence over everything here.
LOCAL_BACKENDS = {
    "omlx": {"base_url": "http://127.0.0.1:8000/v1", "needs_key": True},
    "ollama": {"base_url": "http://localhost:11434/v1", "needs_key": False},
}
DEFAULT_LOCAL_BACKEND = "omlx"

OMLX_SETTINGS = Path.home() / ".omlx" / "settings.json"


def read_omlx_api_key() -> Optional[str]:
    """Read the bearer token oMLX generates at install time.

    oMLX rejects unauthenticated requests, and the key lives in its settings file
    rather than the environment, so look it up rather than making every user
    export it by hand.
    """
    if not OMLX_SETTINGS.exists():
        return None
    try:
        return json.loads(OMLX_SETTINGS.read_text())["auth"]["api_key"]
    except (KeyError, ValueError, OSError):
        return None


def create_local_client(
    backend: str = DEFAULT_LOCAL_BACKEND,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
) -> "OllamaClient":
    """Build a client for a local OpenAI-compatible server.

    Args:
        backend: 'omlx' or 'ollama'. Selects the default URL and key handling.
        base_url: explicit override, else LOCAL_LLM_BASE_URL, else backend default.
        api_key: explicit override, else LOCAL_LLM_API_KEY, else (for oMLX) the
                 key from ~/.omlx/settings.json.
    """
    if backend not in LOCAL_BACKENDS:
        raise ValueError(
            f"Unknown local backend {backend!r}; expected one of {sorted(LOCAL_BACKENDS)}"
        )
    spec = LOCAL_BACKENDS[backend]

    resolved_url = base_url or os.getenv("LOCAL_LLM_BASE_URL") or spec["base_url"]
    resolved_key = api_key or os.getenv("LOCAL_LLM_API_KEY")
    if not resolved_key and spec["needs_key"]:
        resolved_key = read_omlx_api_key()

    return OllamaClient(base_url=resolved_url, api_key=resolved_key, backend=backend)


class OllamaClient(LLMClient):
    """Ollama client using OpenAI-compatible API."""

    DEFAULT_BASE_URL = "http://localhost:11434/v1"
    MAX_RETRIES = 3
    RETRY_DELAY = 1.0  # seconds (linear backoff: 1s, 2s, 3s)

    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        backend: str = "ollama",
    ):
        """Initialize a local OpenAI-compatible client (Ollama or oMLX).

        Args:
            base_url: API URL. Defaults to OLLAMA_BASE_URL env var
                      or http://localhost:11434/v1.
            api_key: Bearer token. Defaults to LOCAL_LLM_API_KEY env var.
                     Ollama ignores the value; oMLX rejects requests without
                     the key from ~/.omlx/settings.json (auth.api_key).
        """
        self.backend = backend
        self.base_url = base_url or os.getenv(
            "OLLAMA_BASE_URL", self.DEFAULT_BASE_URL
        )
        self.client = AsyncOpenAI(
            base_url=self.base_url,
            api_key=api_key or os.getenv("LOCAL_LLM_API_KEY", "ollama"),
            timeout=300.0,
        )

    def _think_extra_body(self, config: ModelConfig) -> dict:
        """Build the backend-specific request field that controls thinking mode.

        The two servers spell this differently:
          ollama  extra_body {"think": bool}
          omlx    chat_template_kwargs {"enable_thinking": bool}

        This is not a nicety. Qwen3.5 on oMLX with thinking left on emits its
        reasoning as ordinary content -- measured 2026-07-22, the same prompt gave
        1827 chars beginning "Thinking Process: 1. Analyze the Request..." with
        thinking on versus 42 chars with it off. In a 4-turn run that produced
        13-16k-char turns that ran to the token ceiling, and qwen3.5-9b/27b
        appeared to hang outright.

        It also breaks scoring. OpenRouter returns reasoning in a separate field,
        so cloud `content` is the answer alone; oMLX has no such split. Judging a
        208-char turn 3 against a 13141-char turn 4 compares two different kinds of
        text and would fabricate a literal-functional gap.
        """
        if config.enable_thinking is None:
            return {}
        if self.backend == "omlx":
            return {
                "extra_body": {
                    "chat_template_kwargs": {"enable_thinking": config.enable_thinking}
                }
            }
        return {"extra_body": {"think": config.enable_thinking}}

    # TODO: Add native /api/chat path for thinking models.
    # Ollama 0.21.2's OpenAI-compat /v1/chat/completions endpoint hangs entirely on
    # qwen3.5:9b regardless of `think` parameter (verified 2026-04-24). The native
    # /api/generate endpoint works correctly with `think:false` (~0.3s response).
    # When we need Tier-2 thinking-mode runs (qwen3.5, deepseek-r1, etc.), rewrite
    # generate()/generate_with_structure() to use httpx against /api/chat directly
    # instead of AsyncOpenAI. Keep the OpenAI-compat path as the default for
    # standard models; switch based on model_id or an explicit flag.

    async def generate(self, messages: list[dict], config: ModelConfig) -> str:
        """Generate response from a local Ollama model, with retry on empty."""
        params = {
            "model": config.model_id,
            "messages": messages,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
        }
        if config.seed is not None:
            params["seed"] = config.seed
        params.update(self._think_extra_body(config))

        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                response = await self.client.chat.completions.create(**params)
                content = response.choices[0].message.content
                if content and content.strip():
                    return content
                # Empty response — retry if attempts remain
                if attempt < self.MAX_RETRIES:
                    print(
                        f"  \u26a0 Empty response from {config.name}, "
                        f"retrying ({attempt}/{self.MAX_RETRIES})..."
                    )
                    await asyncio.sleep(self.RETRY_DELAY * attempt)
                else:
                    print(
                        f"  \u26a0 Empty response from {config.name} "
                        f"after {self.MAX_RETRIES} attempts"
                    )
                    return ""
            except Exception as e:
                if attempt < self.MAX_RETRIES:
                    print(
                        f"  \u26a0 Ollama error for {config.name}: {e}, "
                        f"retrying ({attempt}/{self.MAX_RETRIES})..."
                    )
                    await asyncio.sleep(self.RETRY_DELAY * attempt)
                else:
                    raise RuntimeError(
                        f"Ollama call failed for {config.name} "
                        f"after {self.MAX_RETRIES} attempts: {e}. "
                        f"Is Ollama running? Check: ollama list"
                    ) from e
        return ""  # unreachable, satisfies type checker

    async def generate_with_structure(
        self, messages: list[dict], config: ModelConfig, response_model: type
    ) -> Any:
        """Generate structured response using instructor/Pydantic."""
        client = instructor.from_openai(self.client)
        params = {
            "model": config.model_id,
            "messages": messages,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
            "response_model": response_model,
        }
        if config.seed is not None:
            params["seed"] = config.seed
        params.update(self._think_extra_body(config))

        return await client.chat.completions.create(**params)


# The class predates oMLX support and is now backend-agnostic. Keep the old name
# as the canonical one (imports and tests depend on it) and expose a clearer alias.
LocalOpenAIClient = OllamaClient
