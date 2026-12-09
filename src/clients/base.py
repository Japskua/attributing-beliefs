"""
Unified API Client for Functional ToM Study
Supports OpenAI, Anthropic, Google, and Together AI
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Dict, Any
import asyncio
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

@dataclass
class ModelConfig:
    """Configuration for LLM API calls."""
    name: str
    provider: str
    model_id: str
    max_tokens: int = 1024
    temperature: float = 0.0
    seed: Optional[int] = 42
    # Tri-state: True = force thinking on, False = force off, None = provider default.
    # Currently honored only by OllamaClient (passed as `think` in extra_body).
    enable_thinking: Optional[bool] = None

    def __post_init__(self):
        """Validate configuration."""
        valid_providers = ["openai", "anthropic", "google", "together", "openrouter", "ollama"]
        if self.provider not in valid_providers:
            raise ValueError(f"Provider must be one of {valid_providers}")


class LLMClient(ABC):
    """Abstract base class for LLM API clients."""
    
    @abstractmethod
    async def generate(self, messages: list[dict], config: ModelConfig) -> str:
        """Generate response from LLM.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            config: ModelConfig with generation parameters
            
        Returns:
            Generated text response
        """
        pass
    
    @abstractmethod
    async def generate_with_structure(self, messages: list[dict], config: ModelConfig, 
                                      response_model: type) -> Any:
        """Generate structured response using instructor/Pydantic."""
        pass


class OpenAIClient(LLMClient):
    """OpenAI API client."""
    
    def __init__(self):
        from openai import AsyncOpenAI
        self.client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    
    async def generate(self, messages: list[dict], config: ModelConfig) -> str:
        params = {
            "model": config.model_id,
            "messages": messages,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens
        }
        if config.seed is not None:
            params["seed"] = config.seed
            
        response = await self.client.chat.completions.create(**params)
        return response.choices[0].message.content
    
    async def generate_with_structure(self, messages: list[dict], config: ModelConfig,
                                      response_model: type) -> Any:
        import instructor
        client = instructor.from_openai(self.client)
        
        params = {
            "model": config.model_id,
            "messages": messages,
            "temperature": config.temperature,
            "response_model": response_model
        }
        if config.seed is not None:
            params["seed"] = config.seed
            
        return await client.chat.completions.create(**params)


class AnthropicClient(LLMClient):
    """Anthropic API client."""
    
    def __init__(self):
        from anthropic import AsyncAnthropic
        self.client = AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    
    async def generate(self, messages: list[dict], config: ModelConfig) -> str:
        # Convert messages to Anthropic format
        system_msg = ""
        user_messages = []
        
        for msg in messages:
            if msg["role"] == "system":
                system_msg = msg["content"]
            else:
                user_messages.append(msg)
        
        # Anthropic uses alternating user/assistant
        response = await self.client.messages.create(
            model=config.model_id,
            max_tokens=config.max_tokens,
            temperature=config.temperature,
            system=system_msg if system_msg else None,
            messages=user_messages
        )
        return response.content[0].text
    
    async def generate_with_structure(self, messages: list[dict], config: ModelConfig,
                                      response_model: type) -> Any:
        import instructor
        client = instructor.from_anthropic(self.client)
        
        system_msg = ""
        user_messages = []
        
        for msg in messages:
            if msg["role"] == "system":
                system_msg = msg["content"]
            else:
                user_messages.append(msg)
        
        return await client.messages.create(
            model=config.model_id,
            max_tokens=config.max_tokens,
            temperature=config.temperature,
            system=system_msg if system_msg else None,
            messages=user_messages,
            response_model=response_model
        )


class GoogleClient(LLMClient):
    """Google Gemini API client."""
    
    def __init__(self):
        import google.generativeai as genai
        genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
        self.genai = genai
    
    async def generate(self, messages: list[dict], config: ModelConfig) -> str:
        # Convert to Gemini format
        model = self.genai.GenerativeModel(config.model_id)
        
        # Extract system and user messages
        system_msg = ""
        user_content = ""
        
        for msg in messages:
            if msg["role"] == "system":
                system_msg = msg["content"]
            elif msg["role"] == "user":
                user_content += msg["content"] + "\n"
        
        # Combine system + user for Gemini
        full_prompt = f"{system_msg}\n\n{user_content}" if system_msg else user_content
        
        response = model.generate_content(
            full_prompt,
            generation_config=self.genai.GenerationConfig(
                temperature=config.temperature,
                max_output_tokens=config.max_tokens
            )
        )
        return response.text
    
    async def generate_with_structure(self, messages: list[dict], config: ModelConfig,
                                      response_model: type) -> Any:
        # For structured output, use instructor with Gemini
        import instructor
        
        # Create a wrapper that mimics OpenAI interface for instructor
        class GeminiWrapper:
            def __init__(self, client):
                self.client = client
                self.model_id = config.model_id
            
            async def chat_completions_create(self, **kwargs):
                model = self.client.genai.GenerativeModel(self.model_id)
                messages = kwargs.get("messages", [])
                
                system_msg = ""
                user_content = ""
                for msg in messages:
                    if msg["role"] == "system":
                        system_msg = msg["content"]
                    elif msg["role"] == "user":
                        user_content += msg["content"] + "\n"
                
                full_prompt = f"{system_msg}\n\n{user_content}" if system_msg else user_content
                
                response = model.generate_content(full_prompt)
                return type('Response', (), {
                    'choices': [type('Choice', (), {
                        'message': type('Message', (), {'content': response.text})
                    })()]
                })()
        
        wrapper = GeminiWrapper(self)
        client = instructor.from_openai(wrapper)
        
        return await client.chat.completions.create(
            model=config.model_id,
            messages=messages,
            temperature=config.temperature,
            response_model=response_model
        )


class TogetherClient(LLMClient):
    """Together AI API client for open-source models."""
    
    def __init__(self):
        from together import AsyncTogether
        self.client = AsyncTogether(api_key=os.getenv("TOGETHER_API_KEY"))
    
    async def generate(self, messages: list[dict], config: ModelConfig) -> str:
        response = await self.client.chat.completions.create(
            model=config.model_id,
            messages=messages,
            temperature=config.temperature,
            max_tokens=config.max_tokens
        )
        return response.choices[0].message.content
    
    async def generate_with_structure(self, messages: list[dict], config: ModelConfig,
                                      response_model: type) -> Any:
        import instructor
        client = instructor.from_openai(self.client)
        
        return await client.chat.completions.create(
            model=config.model_id,
            messages=messages,
            temperature=config.temperature,
            response_model=response_model
        )


class OpenRouterClientWrapper(LLMClient):
    """Wrapper for OpenRouter client to match LLMClient interface."""
    
    def __init__(self):
        from src.clients.openrouter import OpenRouterClient
        self.client = OpenRouterClient()
    
    async def generate(self, messages: list[dict], config: ModelConfig) -> str:
        return await self.client.generate(messages, config)
    
    async def generate_with_structure(self, messages: list[dict], config: ModelConfig,
                                      response_model: type) -> Any:
        return await self.client.generate_with_structure(messages, config, response_model)


class UnifiedClient:
    """Unified interface for all LLM providers."""
    
    def __init__(self, use_openrouter: bool = False):
        """Initialize unified client.
        
        Args:
            use_openrouter: If True, use OpenRouter for all providers.
                           If False, use individual API clients.
        """
        self.use_openrouter = use_openrouter
        
        if use_openrouter:
            # Use OpenRouter for everything
            self.clients: Dict[str, LLMClient] = {
                "openrouter": OpenRouterClientWrapper()
            }
        else:
            # Use individual API clients
            self.clients: Dict[str, LLMClient] = {
                "openai": OpenAIClient(),
                "anthropic": AnthropicClient(),
                "google": GoogleClient(),
                "together": TogetherClient()
            }
    
    async def generate(self, messages: list[dict], config: ModelConfig) -> str:
        """Generate text from specified model."""
        if self.use_openrouter:
            # All requests go through OpenRouter
            client = self.clients["openrouter"]
        else:
            client = self.clients.get(config.provider)
            if not client:
                raise ValueError(f"Unknown provider: {config.provider}")
        return await client.generate(messages, config)
    
    async def generate_with_structure(self, messages: list[dict], config: ModelConfig,
                                      response_model: type) -> Any:
        """Generate structured output."""
        if self.use_openrouter:
            # All requests go through OpenRouter
            client = self.clients["openrouter"]
        else:
            client = self.clients.get(config.provider)
            if not client:
                raise ValueError(f"Unknown provider: {config.provider}")
        return await client.generate_with_structure(messages, config, response_model)


# Predefined model configurations for the study
MODEL_CONFIGS = {
    "gpt-4o": ModelConfig(
        name="gpt-4o",
        provider="openai",
        model_id="gpt-4o-2024-08-06"
    ),
    "claude-3.5-sonnet": ModelConfig(
        name="claude-3.5-sonnet",
        provider="anthropic",
        model_id="claude-3-5-sonnet-20241022"
    ),
    "gemini-2.0-flash": ModelConfig(
        name="gemini-2.0-flash",
        provider="google",
        model_id="gemini-2.0-flash-exp"
    ),
    "llama-3.1-70b": ModelConfig(
        name="llama-3.1-70b",
        provider="together",
        model_id="meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo"
    ),
    "qwen2.5-72b": ModelConfig(
        name="qwen2.5-72b",
        provider="together",
        model_id="Qwen/Qwen2.5-72B-Instruct-Turbo"
    )
}


async def test_client():
    """Test the unified client."""
    client = UnifiedClient()
    config = MODEL_CONFIGS["gpt-4o"]
    
    messages = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Say 'Hello, ToM Study!' and nothing else."}
    ]
    
    response = await client.generate(messages, config)
    print(f"Response from {config.name}: {response}")
    return response


if __name__ == "__main__":
    asyncio.run(test_client())
