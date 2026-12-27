from __future__ import annotations

import httpx

from app.services.ai.base import AIProvider, LLMResponse

# Approximate Groq blended pricing per 1M tokens for telemetry estimates
GROQ_INPUT_PER_M = 0.59
GROQ_OUTPUT_PER_M = 0.79


class GroqProvider(AIProvider):
    """Production LLM adapter for Groq (OpenAI-compatible /chat/completions)."""

    def __init__(self, api_key: str, model: str, base_url: str = "https://api.groq.com/openai/v1") -> None:
        self.provider_name = "groq"
        self.model_name = model
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    async def generate_json(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        if not self.api_key:
            raise ValueError("GROQ_API_KEY is not configured.")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model_name,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        async with httpx.AsyncClient(timeout=45.0) as client:
            res = await client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
            res.raise_for_status()
            data = res.json()

        content = data.get("choices", [{}])[0].get("message", {}).get("content", "{}")
        usage = data.get("usage", {})
        prompt_tokens = int(usage.get("prompt_tokens", 0))
        completion_tokens = int(usage.get("completion_tokens", 0))
        cost = (prompt_tokens / 1_000_000) * GROQ_INPUT_PER_M + (completion_tokens / 1_000_000) * GROQ_OUTPUT_PER_M

        return LLMResponse(
            content=content,
            provider=self.provider_name,
            model=self.model_name,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            estimated_cost_usd=round(cost, 6),
        )
