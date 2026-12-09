"""
OpenRouter API Client for Functional ToM Study
Provides unified access to multiple LLM providers through OpenRouter.
"""

import os
from typing import Optional, Any
from openai import AsyncOpenAI
import instructor

from src.clients.base import LLMClient, ModelConfig


class OpenRouterClient(LLMClient):
    """OpenRouter API client - unified access to multiple providers."""

    BASE_URL = "https://openrouter.ai/api/v1"

    # How many times to double max_tokens when a reasoning model exhausts its budget
    # before emitting any content. 2 gives 1024 -> 2048 -> 4096.
    REASONING_BUDGET_RETRIES = 2

    # Model ID mappings from OpenRouter to our internal names
    # Updated with latest cutting-edge models as of 2026
    MODEL_MAPPINGS = {
        # === CUTTING-EDGE MODELS (Latest Available) ===
        # OpenAI - Latest GPT-5.2
        "gpt-5.2": "openai/gpt-5.2",
        "gpt-4o": "openai/gpt-4o",
        "gpt-4o-mini": "openai/gpt-4o-mini",
        "gpt-4-turbo": "openai/gpt-4-turbo",
        
        # Anthropic - Latest Claude Opus 4.7 + judge models (Sonnet 4.6, Haiku 4.5)
        "claude-opus-4.7": "anthropic/claude-opus-4.7",
        "claude-opus-4.6": "anthropic/claude-opus-4.6",
        "claude-sonnet-4.6": "anthropic/claude-sonnet-4.6",
        "claude-haiku-4.5": "anthropic/claude-haiku-4.5",
        # Cheap OpenAI + Google judges for cost-comparison pilots
        "gpt-5.4-mini": "openai/gpt-5.4-mini",
        "gpt-5-nano": "openai/gpt-5-nano",
        "gemini-2.5-flash": "google/gemini-2.5-flash",
        "gemini-3-flash-preview": "google/gemini-3-flash-preview",
        "claude-3.5-sonnet": "anthropic/claude-3.5-sonnet",  # NOTE: dead on OpenRouter as of 2026-05
        "claude-3.5-sonnet-20241022": "anthropic/claude-3.5-sonnet:beta",
        "claude-3-opus": "anthropic/claude-3-opus",
        "claude-3-haiku": "anthropic/claude-3-haiku",

        # Google - Latest Gemini 3.1 Pro Preview (judge model)
        "gemini-3.1-pro-preview": "google/gemini-3.1-pro-preview",
        "gemini-3-pro-preview": "google/gemini-3-pro-preview",  # NOTE: dead on OpenRouter as of 2026-05
        "gemini-2.0-flash": "google/gemini-2.0-flash-001",
        "gemini-2.0-flash-thinking": "google/gemini-2.0-flash-thinking-exp:free",
        "gemini-1.5-pro": "google/gemini-1.5-pro",
        "gemini-1.5-flash": "google/gemini-1.5-flash",
        
        # Meta - Latest Llama 4 Maverick
        "llama-4-maverick": "meta-llama/llama-4-maverick",
        "llama-3.3-70b": "meta-llama/llama-3.3-70b-instruct",
        "llama-3.1-70b": "meta-llama/llama-3.1-70b-instruct",
        "llama-3.1-405b": "meta-llama/llama-3.1-405b-instruct",
        "llama-3.1-8b": "meta-llama/llama-3.1-8b-instruct",
        "llama-3-70b": "meta-llama/llama-3-70b-instruct",
        
        # DeepSeek - Latest v3.2
        "deepseek-v3.2": "deepseek/deepseek-v3.2",
        "deepseek-chat": "deepseek/deepseek-chat",
        "deepseek-r1": "deepseek/deepseek-r1",
        
        # Mistral - Latest Large 2512
        "mistral-large-2512": "mistralai/mistral-large-2512",
        "mistral-large": "mistralai/mistral-large",
        "mistral-medium": "mistralai/mistral-medium",
        "mixtral-8x22b": "mistralai/mixtral-8x22b-instruct",
        
        # Moonshot AI - Latest Kimi K2.5
        "kimi-k2.5": "moonshotai/kimi-k2.5",
        
        # Qwen frontier (open weights)
        "qwen3.5-397b": "qwen/qwen3.5-397b-a17b",
        "qwen3.5-plus": "qwen/qwen3.5-plus-02-15",
        "qwen3-235b": "qwen/qwen3-235b-a22b",
        "qwen2.5-72b": "qwen/qwen-2.5-72b-instruct",
        "qwen2.5-32b": "qwen/qwen-2.5-32b-instruct",
        "qwen2.5-14b": "qwen/qwen-2.5-14b-instruct",

        # DeepSeek V4 (released Apr 2026, MIT license)
        "deepseek-v4-pro": "deepseek/deepseek-v4-pro",
        "deepseek-v4-flash": "deepseek/deepseek-v4-flash",

        # Meta Llama 4 family
        "llama-4-scout": "meta-llama/llama-4-scout",

        # Google Gemma 4 (open weights, 2026)
        "gemma-4-31b": "google/gemma-4-31b-it",
        "gemma-4-26b-a4b": "google/gemma-4-26b-a4b-it",

        # === AAAI-27 QWEN3.5 SCALING LADDER (open weights, one generation) ===
        # Rungs 4B/9B/27B are dense; 122B/397B are MoE (architecture co-varies with
        # scale at the top, so the dense trio carries the primary scale analysis).
        # 4B/9B/27B also run locally on oMLX at 4-bit -- use --local for those.
        # NB: qwen "plus"/"max"/"flash" are Alibaba's CLOSED API tier. Only the
        # numbered models are open weights. Do not add them to this study.
        "qwen3.5-9b": "qwen/qwen3.5-9b",
        "qwen3.5-27b": "qwen/qwen3.5-27b",
        "qwen3.5-122b-a10b": "qwen/qwen3.5-122b-a10b",
        "qwen3.5-397b-a17b": "qwen/qwen3.5-397b-a17b",

        # === AAAI-27 CROSS-VENDOR FRONTIER (open weights, 2026) ===
        "glm-5.2": "z-ai/glm-5.2",
        "kimi-k2.6": "moonshotai/kimi-k2.6",
        "kimi-k3": "moonshotai/kimi-k3",
        "nemotron-3-ultra": "nvidia/nemotron-3-ultra-550b-a55b",

        # IBM Granite 4.1 -- fully open weights + training detail. Consumer tier;
        # runs locally on oMLX, listed here so it can be cross-checked on OpenRouter.
        "granite-4.1-8b": "ibm-granite/granite-4.1-8b",

        # === CONSUMER TIER (≤8B params, fits 16GB RAM at 4-bit) ===
        # Qwen ≤6B is not on OpenRouter; smallest Qwen is qwen3-8b
        "qwen3-8b": "qwen/qwen3-8b",
        "llama-3.2-3b": "meta-llama/llama-3.2-3b-instruct",
        "llama-3.2-1b": "meta-llama/llama-3.2-1b-instruct",
        "gemma-3-4b": "google/gemma-3-4b-it",
        "gemma-3-1b": "google/gemma-3-1b-it",
        "gemma-3n-e4b": "google/gemma-3n-e4b-it",
        "phi-4-mini": "microsoft/phi-4-mini-instruct",

        # Other popular models
        "minimax-m2.5": "minimax/minimax-m2.5",
        "command-r-plus": "cohere/command-r-plus",
        "grok-beta": "x-ai/grok-beta",

        # Free tier models (may have rate limits)
        "gemini-2.0-flash-free": "google/gemini-2.0-flash-thinking-exp:free",
        
        # === LEGACY/OLDER MODELS (For Evolution Analysis) ===
        
        # OpenAI - Legacy Models
        "gpt-4": "openai/gpt-4",
        "gpt-4-32k": "openai/gpt-4-32k",
        "gpt-3.5-turbo": "openai/gpt-3.5-turbo",
        
        # Anthropic - Legacy Claude
        "claude-2": "anthropic/claude-2",
        "claude-2.1": "anthropic/claude-2.1",
        "claude-instant-1.2": "anthropic/claude-instant-1.2",
        
        # Google - Legacy Gemini
        "gemini-pro": "google/gemini-pro",
        "gemini-pro-1.5": "google/gemini-pro-1.5",
        
        # Meta - Legacy Llama
        "llama-2-70b": "meta-llama/llama-2-70b-chat",
        "llama-2-13b": "meta-llama/llama-2-13b-chat",
        
        # Mistral - Legacy
        "mistral-7b": "mistralai/mistral-7b-instruct",
        "mistral-small": "mistralai/mistral-small",
    }
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize OpenRouter client.
        
        Args:
            api_key: OpenRouter API key (defaults to OPENROUTER_API_KEY env var)
        """
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError(
                "OpenRouter API key required. Set OPENROUTER_API_KEY environment variable "
                "or pass api_key parameter."
            )
        
        # Create OpenAI-compatible client pointing to OpenRouter
        self.client = AsyncOpenAI(
            base_url=self.BASE_URL,
            api_key=self.api_key,
        )
        
        # Optional: Set site info for OpenRouter rankings
        self.site_url = os.getenv("OPENROUTER_SITE_URL", "")
        self.site_name = os.getenv("OPENROUTER_SITE_NAME", "Functional ToM Study")
    
    def _get_model_id(self, config: ModelConfig) -> str:
        """Get OpenRouter model ID from config."""
        # Check if it's already a full OpenRouter ID
        if config.model_id.startswith("openai/") or \
           config.model_id.startswith("anthropic/") or \
           config.model_id.startswith("google/") or \
           config.model_id.startswith("meta-llama/") or \
           config.model_id.startswith("qwen/"):
            return config.model_id
        
        # Map from internal name to OpenRouter ID
        if config.name in self.MODEL_MAPPINGS:
            return self.MODEL_MAPPINGS[config.name]
        
        # Try model_id as key
        if config.model_id in self.MODEL_MAPPINGS:
            return self.MODEL_MAPPINGS[config.model_id]
        
        # If no mapping found, assume it's already an OpenRouter ID
        return config.model_id
    
    def _get_extra_headers(self) -> dict:
        """Get extra headers for OpenRouter (optional site info)."""
        headers = {}
        if self.site_url:
            headers["HTTP-Referer"] = self.site_url
        if self.site_name:
            headers["X-Title"] = self.site_name
        return headers
    
    async def generate(self, messages: list[dict], config: ModelConfig) -> str:
        """Generate response via OpenRouter.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            config: ModelConfig with generation parameters
            
        Returns:
            Generated text response
        """
        model_id = self._get_model_id(config)
        
        params = {
            "model": model_id,
            "messages": messages,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
            "extra_headers": self._get_extra_headers()
        }
        
        # Add seed if specified (note: not all models support seed)
        if config.seed is not None:
            params["seed"] = config.seed

        # S3 finding (2026-07-24): glm-5.2 reasons by default on OpenRouter and
        # burned the entire escalated budget (4096) on hidden reasoning with no
        # content. The simulation study pre-registers thinking DISABLED for
        # every model; enable_thinking=False now sends OpenRouter's
        # cross-provider reasoning switch. Models that cannot disable
        # reasoning ignore it, and the budget-escalation loop below still
        # applies as the backstop.
        if config.enable_thinking is False:
            params["extra_body"] = {"reasoning": {"enabled": False}}

        # Reasoning models spend the token budget on hidden reasoning before writing
        # any content. If max_tokens runs out first the API returns content=None with
        # finish_reason='length' — a *successful* call with no answer. Returning "" for
        # that silently scores the turn 0, and because deeper ToM levels provoke longer
        # reasoning, the failure correlates with task difficulty and fabricates a
        # developmental trajectory. Escalate the budget instead, then fail loudly.
        for attempt in range(self.REASONING_BUDGET_RETRIES + 1):
            try:
                response = await self.client.chat.completions.create(**params)

                # Check for errors in response
                if hasattr(response, 'error') and response.error:
                    raise RuntimeError(f"OpenRouter error: {response.error}")

                choice = response.choices[0]
                content = choice.message.content

                if content and content.strip():
                    return content

                truncated = getattr(choice, "finish_reason", None) == "length"
                if truncated and attempt < self.REASONING_BUDGET_RETRIES:
                    params["max_tokens"] *= 2
                    print(
                        f"  ⚠️  {config.name}: reasoning consumed the whole budget "
                        f"(finish_reason=length, no content). "
                        f"Retrying with max_tokens={params['max_tokens']}."
                    )
                    continue

                raise RuntimeError(
                    f"Empty response from {config.name} ({model_id}) after "
                    f"{attempt + 1} attempt(s), finish_reason="
                    f"{getattr(choice, 'finish_reason', 'unknown')}, "
                    f"max_tokens={params['max_tokens']}. Refusing to return an empty "
                    f"turn: it would be scored 0 and silently corrupt the results."
                )

            except Exception as e:
                # Provide helpful error message
                if "model" in str(e).lower() and "not found" in str(e).lower():
                    available = ", ".join(self.MODEL_MAPPINGS.keys())
                    raise RuntimeError(
                        f"Model '{config.name}' not found on OpenRouter. "
                        f"Available mappings: {available}. "
                        f"You can also use full OpenRouter IDs like 'openai/gpt-4o'"
                    ) from e
                # Re-raise with more context
                raise RuntimeError(f"API call failed for {config.name}: {e}") from e

        raise RuntimeError(f"Unreachable retry exit for {config.name}")

    async def generate_with_structure(
        self, 
        messages: list[dict], 
        config: ModelConfig,
        response_model: type
    ) -> Any:
        """Generate structured response using instructor/Pydantic.
        
        Args:
            messages: List of message dicts
            config: ModelConfig with generation parameters
            response_model: Pydantic model class for structured output
            
        Returns:
            Instance of response_model
        """
        model_id = self._get_model_id(config)
        
        # Use instructor with OpenRouter client
        client = instructor.from_openai(self.client)
        
        params = {
            "model": model_id,
            "messages": messages,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
            "response_model": response_model,
            "extra_headers": self._get_extra_headers()
        }
        
        if config.seed is not None:
            params["seed"] = config.seed
        
        return await client.chat.completions.create(**params)
    
    def list_available_models(self) -> list[str]:
        """List all available model mappings."""
        return list(self.MODEL_MAPPINGS.keys())
    
    def get_model_info(self, model_name: str) -> dict:
        """Get information about a model."""
        if model_name not in self.MODEL_MAPPINGS:
            return {"error": f"Model '{model_name}' not found in mappings"}
        
        openrouter_id = self.MODEL_MAPPINGS[model_name]
        
        # Extract provider from ID
        provider = openrouter_id.split("/")[0]
        
        return {
            "internal_name": model_name,
            "openrouter_id": openrouter_id,
            "provider": provider,
        }


# Updated model configurations for OpenRouter
# Includes latest cutting-edge models as of 2026
# Token ceiling for reasoning-capable models. These spend the budget on hidden
# reasoning before emitting any content, so 1024 leaves fifth-order scenarios with
# nothing left to answer with. The client also escalates on truncation, but starting
# high avoids paying for a wasted first attempt.
REASONING_MAX_TOKENS = 4096

OPENROUTER_MODEL_CONFIGS = {
    # === CUTTING-EDGE MODELS (Latest Available) ===
    
    # OpenAI - GPT-5.2 (Latest)
    # Increased max_tokens for fifth-order recursive reasoning tasks
    "gpt-5.2": ModelConfig(
        name="gpt-5.2",
        provider="openrouter",
        model_id="openai/gpt-5.2",
        max_tokens=4096,
        temperature=0.0,
        seed=42
    ),
    "gpt-4o": ModelConfig(
        name="gpt-4o",
        provider="openrouter",
        model_id="openai/gpt-4o",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    
    # Anthropic - Claude Opus 4.7 + judge model (Sonnet 4.6)
    "claude-opus-4.7": ModelConfig(
        name="claude-opus-4.7",
        provider="openrouter",
        model_id="anthropic/claude-opus-4.7",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "claude-opus-4.6": ModelConfig(
        name="claude-opus-4.6",
        provider="openrouter",
        model_id="anthropic/claude-opus-4.6",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "claude-sonnet-4.6": ModelConfig(
        name="claude-sonnet-4.6",
        provider="openrouter",
        model_id="anthropic/claude-sonnet-4.6",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "claude-haiku-4.5": ModelConfig(
        name="claude-haiku-4.5",
        provider="openrouter",
        model_id="anthropic/claude-haiku-4.5",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    # Cheap OpenAI + Google judges for cost-comparison pilots
    "gpt-5.4-mini": ModelConfig(
        name="gpt-5.4-mini",
        provider="openrouter",
        model_id="openai/gpt-5.4-mini",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "gpt-5-nano": ModelConfig(
        name="gpt-5-nano",
        provider="openrouter",
        model_id="openai/gpt-5-nano",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "gemini-2.5-flash": ModelConfig(
        name="gemini-2.5-flash",
        provider="openrouter",
        model_id="google/gemini-2.5-flash",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "gemini-3-flash-preview": ModelConfig(
        name="gemini-3-flash-preview",
        provider="openrouter",
        model_id="google/gemini-3-flash-preview",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "claude-3.5-sonnet": ModelConfig(
        name="claude-3.5-sonnet",
        provider="openrouter",
        model_id="anthropic/claude-3.5-sonnet",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),

    # Google - Gemini 3.1 Pro Preview (current frontier; replaces 3-pro-preview which is dead)
    "gemini-3.1-pro-preview": ModelConfig(
        name="gemini-3.1-pro-preview",
        provider="openrouter",
        model_id="google/gemini-3.1-pro-preview",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "gemini-3-pro-preview": ModelConfig(
        name="gemini-3-pro-preview",
        provider="openrouter",
        model_id="google/gemini-3-pro-preview",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "gemini-2.0-flash": ModelConfig(
        name="gemini-2.0-flash",
        provider="openrouter",
        model_id="google/gemini-2.0-flash-001",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    
    # Meta - Llama 4 Maverick (Latest)
    "llama-4-maverick": ModelConfig(
        name="llama-4-maverick",
        provider="openrouter",
        model_id="meta-llama/llama-4-maverick",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "llama-3.3-70b": ModelConfig(
        name="llama-3.3-70b",
        provider="openrouter",
        model_id="meta-llama/llama-3.3-70b-instruct",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    
    # DeepSeek - v3.2 (Latest)
    "deepseek-v3.2": ModelConfig(
        name="deepseek-v3.2",
        provider="openrouter",
        model_id="deepseek/deepseek-v3.2",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "deepseek-r1": ModelConfig(
        name="deepseek-r1",
        provider="openrouter",
        model_id="deepseek/deepseek-r1",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    
    # Mistral - Large 2512 (Latest)
    "mistral-large-2512": ModelConfig(
        name="mistral-large-2512",
        provider="openrouter",
        model_id="mistralai/mistral-large-2512",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "mistral-large": ModelConfig(
        name="mistral-large",
        provider="openrouter",
        model_id="mistralai/mistral-large",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    
    # Moonshot AI - Kimi K2.5 (Latest)
    "kimi-k2.5": ModelConfig(
        name="kimi-k2.5",
        provider="openrouter",
        model_id="moonshotai/kimi-k2.5",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    
    # Qwen models
    "qwen2.5-72b": ModelConfig(
        name="qwen2.5-72b",
        provider="openrouter",
        model_id="qwen/qwen-2.5-72b-instruct",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "qwen3.5-plus": ModelConfig(
        name="qwen3.5-plus",
        provider="openrouter",
        model_id="qwen/qwen3.5-plus-02-15",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "minimax-m2.5": ModelConfig(
        name="minimax-m2.5",
        provider="openrouter",
        model_id="minimax/minimax-m2.5",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),

    # === FRONTIER OPEN-WEIGHT TIER (added for AAAI 2027 open-models scope) ===
    "deepseek-v4-pro": ModelConfig(
        name="deepseek-v4-pro",
        provider="openrouter",
        model_id="deepseek/deepseek-v4-pro",
        max_tokens=4096,
        temperature=0.0,
        seed=42,
    ),
    "deepseek-v4-flash": ModelConfig(
        name="deepseek-v4-flash",
        provider="openrouter",
        model_id="deepseek/deepseek-v4-flash",
        max_tokens=1024,
        temperature=0.0,
        seed=42,
    ),
    "qwen3.5-397b": ModelConfig(
        name="qwen3.5-397b",
        provider="openrouter",
        model_id="qwen/qwen3.5-397b-a17b",
        max_tokens=1024,
        temperature=0.0,
        seed=42,
    ),
    "qwen3-235b": ModelConfig(
        name="qwen3-235b",
        provider="openrouter",
        model_id="qwen/qwen3-235b-a22b",
        max_tokens=1024,
        temperature=0.0,
        seed=42,
    ),
    "llama-4-scout": ModelConfig(
        name="llama-4-scout",
        provider="openrouter",
        model_id="meta-llama/llama-4-scout",
        max_tokens=1024,
        temperature=0.0,
        seed=42,
    ),
    "gemma-4-31b": ModelConfig(
        name="gemma-4-31b",
        provider="openrouter",
        model_id="google/gemma-4-31b-it",
        max_tokens=REASONING_MAX_TOKENS,
        temperature=0.0,
        seed=42,
    ),

    # === AAAI-27 MODEL SET ===
    # Every model here gets REASONING_MAX_TOKENS. Smoke testing on 2026-07-22 showed
    # deepseek-v4-pro and kimi-k2.6 spending an entire 1024-token budget on hidden
    # reasoning and returning content=None with finish_reason='length' -- a
    # *successful* call with no answer, which the old client turned into "" and the
    # judges would have scored 0. Because harder ToM levels provoke longer reasoning,
    # that failure correlates with task difficulty and would have manufactured a
    # developmental trajectory out of nothing.

    # --- Qwen3.5 scaling ladder (dense: 9b/27b; MoE: 122b/397b) ---
    "qwen3.5-9b": ModelConfig(
        name="qwen3.5-9b",
        provider="openrouter",
        model_id="qwen/qwen3.5-9b",
        max_tokens=REASONING_MAX_TOKENS,
        temperature=0.0,
        seed=42,
    ),
    "qwen3.5-27b": ModelConfig(
        name="qwen3.5-27b",
        provider="openrouter",
        model_id="qwen/qwen3.5-27b",
        max_tokens=REASONING_MAX_TOKENS,
        temperature=0.0,
        seed=42,
    ),
    "qwen3.5-122b-a10b": ModelConfig(
        name="qwen3.5-122b-a10b",
        provider="openrouter",
        model_id="qwen/qwen3.5-122b-a10b",
        max_tokens=REASONING_MAX_TOKENS,
        temperature=0.0,
        seed=42,
    ),
    "qwen3.5-397b-a17b": ModelConfig(
        name="qwen3.5-397b-a17b",
        provider="openrouter",
        model_id="qwen/qwen3.5-397b-a17b",
        max_tokens=REASONING_MAX_TOKENS,
        temperature=0.0,
        seed=42,
    ),

    # --- Cross-vendor frontier ---
    "glm-5.2": ModelConfig(
        name="glm-5.2",
        provider="openrouter",
        model_id="z-ai/glm-5.2",
        max_tokens=REASONING_MAX_TOKENS,
        temperature=0.0,
        seed=42,
    ),
    "kimi-k2.6": ModelConfig(
        name="kimi-k2.6",
        provider="openrouter",
        model_id="moonshotai/kimi-k2.6",
        max_tokens=REASONING_MAX_TOKENS,
        temperature=0.0,
        seed=42,
    ),
    "kimi-k3": ModelConfig(
        name="kimi-k3",
        provider="openrouter",
        model_id="moonshotai/kimi-k3",
        max_tokens=REASONING_MAX_TOKENS,
        temperature=0.0,
        seed=42,
    ),
    "nemotron-3-ultra": ModelConfig(
        name="nemotron-3-ultra",
        provider="openrouter",
        model_id="nvidia/nemotron-3-ultra-550b-a55b",
        max_tokens=REASONING_MAX_TOKENS,
        temperature=0.0,
        seed=42,
    ),
    "granite-4.1-8b": ModelConfig(
        name="granite-4.1-8b",
        provider="openrouter",
        model_id="ibm-granite/granite-4.1-8b",
        max_tokens=REASONING_MAX_TOKENS,
        temperature=0.0,
        seed=42,
    ),

    # === CONSUMER TIER (≤8B params, fits 16GB RAM at 4-bit quantization) ===
    # Qwen has nothing ≤6B on OpenRouter; qwen3-8b is the smallest available.
    "qwen3-8b": ModelConfig(
        name="qwen3-8b",
        provider="openrouter",
        model_id="qwen/qwen3-8b",
        max_tokens=1024,
        temperature=0.0,
        seed=42,
    ),
    "llama-3.2-3b": ModelConfig(
        name="llama-3.2-3b",
        provider="openrouter",
        model_id="meta-llama/llama-3.2-3b-instruct",
        max_tokens=1024,
        temperature=0.0,
        seed=42,
    ),
    "llama-3.2-1b": ModelConfig(
        name="llama-3.2-1b",
        provider="openrouter",
        model_id="meta-llama/llama-3.2-1b-instruct",
        max_tokens=1024,
        temperature=0.0,
        seed=42,
    ),
    "gemma-3-4b": ModelConfig(
        name="gemma-3-4b",
        provider="openrouter",
        model_id="google/gemma-3-4b-it",
        max_tokens=1024,
        temperature=0.0,
        seed=42,
    ),
    "gemma-3n-e4b": ModelConfig(
        name="gemma-3n-e4b",
        provider="openrouter",
        model_id="google/gemma-3n-e4b-it",
        max_tokens=1024,
        temperature=0.0,
        seed=42,
    ),
    "phi-4-mini": ModelConfig(
        name="phi-4-mini",
        provider="openrouter",
        model_id="microsoft/phi-4-mini-instruct",
        max_tokens=1024,
        temperature=0.0,
        seed=42,
    ),

    # === LEGACY/OLDER MODELS (For Evolution Analysis) ===
    
    # OpenAI - Legacy Models
    "gpt-4": ModelConfig(
        name="gpt-4",
        provider="openrouter",
        model_id="openai/gpt-4",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "gpt-3.5-turbo": ModelConfig(
        name="gpt-3.5-turbo",
        provider="openrouter",
        model_id="openai/gpt-3.5-turbo",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    
    # Anthropic - Legacy Claude
    "claude-2": ModelConfig(
        name="claude-2",
        provider="openrouter",
        model_id="anthropic/claude-2",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "claude-2.1": ModelConfig(
        name="claude-2.1",
        provider="openrouter",
        model_id="anthropic/claude-2.1",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    
    # Google - Legacy Gemini
    "gemini-pro": ModelConfig(
        name="gemini-pro",
        provider="openrouter",
        model_id="google/gemini-pro",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "gemini-1.5-pro": ModelConfig(
        name="gemini-1.5-pro",
        provider="openrouter",
        model_id="google/gemini-1.5-pro",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    
    # Meta - Legacy Llama
    "llama-2-70b": ModelConfig(
        name="llama-2-70b",
        provider="openrouter",
        model_id="meta-llama/llama-2-70b-chat",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "llama-3-70b": ModelConfig(
        name="llama-3-70b",
        provider="openrouter",
        model_id="meta-llama/llama-3-70b-instruct",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    
    # Mistral - Legacy
    "mistral-7b": ModelConfig(
        name="mistral-7b",
        provider="openrouter",
        model_id="mistralai/mistral-7b-instruct",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "mistral-small": ModelConfig(
        name="mistral-small",
        provider="openrouter",
        model_id="mistralai/mistral-small",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "mixtral-8x22b": ModelConfig(
        name="mixtral-8x22b",
        provider="openrouter",
        model_id="mistralai/mixtral-8x22b-instruct",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    
    # Google - More legacy models
    "gemini-1.0-pro": ModelConfig(
        name="gemini-1.0-pro",
        provider="openrouter",
        model_id="google/gemini-1.0-pro",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "gemini-1.5-flash": ModelConfig(
        name="gemini-1.5-flash",
        provider="openrouter",
        model_id="google/gemini-1.5-flash",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    
    # Anthropic - More legacy
    "claude-3-haiku": ModelConfig(
        name="claude-3-haiku",
        provider="openrouter",
        model_id="anthropic/claude-3-haiku",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "claude-3-sonnet": ModelConfig(
        name="claude-3-sonnet",
        provider="openrouter",
        model_id="anthropic/claude-3-sonnet",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "claude-3-opus": ModelConfig(
        name="claude-3-opus",
        provider="openrouter",
        model_id="anthropic/claude-3-opus",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    
    # Meta - More Llama variants
    "llama-3.1-8b": ModelConfig(
        name="llama-3.1-8b",
        provider="openrouter",
        model_id="meta-llama/llama-3.1-8b-instruct",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    "llama-3.1-70b": ModelConfig(
        name="llama-3.1-70b",
        provider="openrouter",
        model_id="meta-llama/llama-3.1-70b-instruct",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
    
    # Qwen - Legacy
    "qwen-2-72b": ModelConfig(
        name="qwen-2-72b",
        provider="openrouter",
        model_id="qwen/qwen-2-72b-instruct",
        max_tokens=1024,
        temperature=0.0,
        seed=42
    ),
}


def create_custom_model_config(model_id: str, name: str = None) -> ModelConfig:
    """Create a custom model config for any OpenRouter model.
    
    Args:
        model_id: Full OpenRouter model ID (e.g., "openai/gpt-5.2")
        name: Optional display name (defaults to model_id)
        
    Returns:
        ModelConfig for the specified model
    """
    return ModelConfig(
        name=name or model_id.split("/")[-1],
        provider="openrouter",
        model_id=model_id,
        max_tokens=1024,
        temperature=0.0,
        seed=42
    )


async def test_openrouter():
    """Test the OpenRouter client."""
    import asyncio
    
    print("Testing OpenRouter Client")
    print("=" * 50)
    
    # Check for API key
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        print("❌ OPENROUTER_API_KEY not set")
        print("Set it with: export OPENROUTER_API_KEY='your-key'")
        return
    
    print("✅ API key found")
    
    # Create client
    client = OpenRouterClient(api_key)
    
    # List available models
    print("\nAvailable models:")
    for model in client.list_available_models():
        info = client.get_model_info(model)
        print(f"  • {model} ({info['provider']})")
    
    # Test with a simple prompt
    print("\nTesting with gemini-2.0-flash (free tier)...")
    
    config = OPENROUTER_MODEL_CONFIGS["gemini-2.0-flash"]
    
    messages = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Say 'OpenRouter test successful!' and nothing else."}
    ]
    
    try:
        response = await client.generate(messages, config)
        print(f"✅ Response: {response}")
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_openrouter())
