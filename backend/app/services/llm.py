"""OpenAI-compatible chat client. Optional: agents fall back to local prose when unset."""

from __future__ import annotations

from dataclasses import dataclass

import httpx

from ..config import settings


class LLMError(RuntimeError):
    pass


@dataclass
class LLMResult:
    text: str
    tokens: int


class LLMClient:
    def __init__(self) -> None:
        self.api_key = settings.llm_api_key
        self.base_url = settings.llm_base_url.rstrip("/")
        self.model = settings.llm_model

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)

    @property
    def mode(self) -> str:
        return "llm" if self.enabled else "local"

    async def chat(self, system: str, prompt: str, *, temperature: float = 0.3, max_tokens: int = 900) -> LLMResult:
        if not self.enabled:
            raise LLMError("LLM is not configured")
        payload = {
            "model": self.model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        try:
            async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
                resp = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
                resp.raise_for_status()
                data = resp.json()
        except Exception as exc:  # network / auth / quota errors surface to the agent
            raise LLMError(f"LLM request failed: {exc}") from exc
        try:
            text = data["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError) as exc:
            raise LLMError("Unexpected LLM response shape") from exc
        usage = data.get("usage") or {}
        tokens = int(usage.get("total_tokens") or (len(prompt) + len(text)) // 2)
        return LLMResult(text=text, tokens=tokens)

    async def try_chat(self, system: str, prompt: str, **kwargs) -> LLMResult | None:
        """Best-effort call: returns None when unconfigured or failed so callers keep local output."""
        if not self.enabled:
            return None
        try:
            return await self.chat(system, prompt, **kwargs)
        except LLMError:
            return None


llm_client = LLMClient()