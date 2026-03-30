import json

from app.services.llm.protocol import LLMClient


class MockLLM:
    """Deterministic responses for CI and offline demos (no API key)."""

    def __init__(self, default_model: str = "mock-model") -> None:
        self.model = default_model

    async def complete(self, messages: list[dict[str, str]], *, model: str | None = None) -> str:
        last_user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        # Heuristic: RAG prompts ask for JSON
        if "Return a single JSON object" in last_user or '"answer"' in last_user:
            return json.dumps(
                {
                    "answer": (
                        "Mock mode: summarizing only from the provided context. "
                        "Set LLM_PROVIDER=openai and OPENAI_API_KEY for real answers."
                    ),
                    "confidence": 0.4,
                }
            )
        return (
            f"[mock] Echo: {last_user[:200]}{'…' if len(last_user) > 200 else ''} "
            f"(set OPENAI_API_KEY for real completions)"
        )
