from __future__ import annotations

import httpx

from app.services.ai.base import AIProvider, LLMResponse


class OllamaProvider(AIProvider):
    """Local LLM adapter for Ollama 0.40.26+ (/api/chat JSON mode)."""

    def __init__(self, base_url: str, model: str) -> None:
        self.provider_name = "ollama"
        self.model_name = model
        self.base_url = base_url.rstrip("/")

    async def generate_json(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        payload = {
            "model": self.model_name,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.1},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            res = await client.post(f"{self.base_url}/api/chat", json=payload)
            res.raise_for_status()
            data = res.json()

        content = data.get("message", {}).get("content", "{}")
        return LLMResponse(
            content=content,
            provider=self.provider_name,
            model=self.model_name,
            prompt_tokens=int(data.get("prompt_eval_count", 0)),
            completion_tokens=int(data.get("eval_count", 0)),
            estimated_cost_usd=0.0,  # Local Ollama inference is free
        )
