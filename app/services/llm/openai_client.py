import json

import httpx

from app.services.llm.protocol import LLMClient


class OpenAICompatibleLLM:
    """OpenAI-compatible Chat Completions over HTTP (easy to swap base URL)."""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        default_model: str,
        timeout_s: float = 60.0,
    ) -> None:
        self._api_key = api_key
        self._base = base_url.rstrip("/")
        self._timeout = timeout_s
        self.model = default_model

    async def complete(self, messages: list[dict[str, str]], *, model: str | None = None) -> str:
        use_model = model or self.model
        url = f"{self._base}/chat/completions"
        payload = {
            "model": use_model,
            "messages": messages,
            "temperature": 0.2,
        }
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            r = await client.post(url, headers=headers, json=payload)
            r.raise_for_status()
            data = r.json()
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as e:
            raise RuntimeError(f"Unexpected OpenAI response shape: {json.dumps(data)[:500]}") from e
