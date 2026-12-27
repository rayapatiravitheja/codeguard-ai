from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class LLMResponse:
    content: str
    provider: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0


class AIProvider(ABC):
    provider_name: str
    model_name: str

    @abstractmethod
    async def generate_json(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        """Executes a chat completion expecting a JSON response string."""
        raise NotImplementedError
