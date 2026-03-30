from typing import Protocol, runtime_checkable


@runtime_checkable
class LLMClient(Protocol):
    """Pluggable LLM backend (OpenAI-compatible HTTP or mock)."""

    model: str

    async def complete(self, messages: list[dict[str, str]], *, model: str | None = None) -> str:
        """Return assistant text (plain or JSON string from model)."""
        ...
