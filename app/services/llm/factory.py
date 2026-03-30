from app.config import Settings
from app.services.llm.mock_llm import MockLLM
from app.services.llm.openai_client import OpenAICompatibleLLM
from app.services.llm.protocol import LLMClient


def get_llm_client(settings: Settings) -> LLMClient:
    provider = settings.llm_provider.lower().strip()
    if provider == "mock":
        return MockLLM(default_model="mock-model")
    if provider == "openai":
        if not settings.openai_api_key.strip():
            return MockLLM(default_model="mock-model-fallback")
        return OpenAICompatibleLLM(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            default_model=settings.openai_chat_model,
        )
    raise ValueError(f"Unknown LLM_PROVIDER: {settings.llm_provider}")
