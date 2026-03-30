import asyncio

from app.config import Settings
from app.services.rag.rag_service import RagService
from app.services.rag.retrieval import TfidfRetriever
from app.services.rag.types import Chunk


class BadJsonLLM:
    model = "bad"

    async def complete(self, messages: list[dict[str, str]], *, model: str | None = None) -> str:
        return "not json"


def test_rag_parse_error_returns_fallback() -> None:
    chunks = [
        Chunk(
            chunk_id="c1",
            doc_id="d1",
            title="T",
            section="S",
            text="JWT signature verification is required before trusting claims.",
        )
    ]
    retriever = TfidfRetriever(chunks)
    settings = Settings(rag_min_similarity=0.01, rag_top_k=3)
    svc = RagService(retriever, settings)
    resp, log = asyncio.run(svc.run_rag(query="JWT verification", llm=BadJsonLLM(), request_id="rid"))
    assert resp.grounded is False
    assert resp.fallback_reason == "llm_output_invalid"
    assert log["decision"] == "parse_error"
    assert resp.sources  # transparency: show retrieved chunks even if parse failed
