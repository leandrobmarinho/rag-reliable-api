import json
import re
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from app.config import Settings
from app.schemas.rag import RagResponse, RagSource
from app.services.llm.protocol import LLMClient
from app.services.rag.retrieval import ScoredChunk, TfidfRetriever

FALLBACK_MESSAGE = (
    "I don't have enough grounded information to answer this from the knowledge base."
)


class RagLLMOutput(BaseModel):
    """Structured subset we ask the model to return; validated before responding."""

    answer: str = Field(min_length=1, max_length=8000)
    confidence: float = Field(ge=0.0, le=1.0)


class RagService:
    def __init__(self, retriever: TfidfRetriever, settings: Settings) -> None:
        self._retriever = retriever
        self._settings = settings

    def _build_context_block(self, scored: list[ScoredChunk]) -> str:
        parts: list[str] = []
        for i, sc in enumerate(scored, start=1):
            label = sc.chunk.section or "Introduction"
            parts.append(
                f"[{i}] doc_id={sc.chunk.doc_id} chunk_id={sc.chunk.chunk_id} "
                f"section={label}\n{sc.chunk.text}"
            )
        return "\n\n".join(parts)

    def _system_prompt(self) -> str:
        return (
            "You are an internal engineering documentation assistant. "
            "You must answer ONLY using the CONTEXT snippets provided by the user. "
            "Do not use outside knowledge. If the CONTEXT is insufficient, say so clearly. "
            "Return a single JSON object with keys: answer (string), confidence (number 0-1)."
        )

    def _user_prompt(self, query: str, context_block: str) -> str:
        return (
            "CONTEXT (authoritative; do not invent facts beyond it):\n"
            f"{context_block}\n\n"
            f"QUESTION:\n{query}\n\n"
            "Return a single JSON object only, no markdown fences, with keys:\n"
            '{"answer": "<string>", "confidence": <0-1>}\n'
            "If CONTEXT does not contain enough information, set answer to explain the gap "
            "and use a low confidence (e.g. 0.1-0.3)."
        )

    @staticmethod
    def _strip_json_fence(raw: str) -> str:
        text = raw.strip()
        m = re.match(r"^```(?:json)?\s*\n(.*)\n```\s*$", text, re.DOTALL | re.IGNORECASE)
        if m:
            return m.group(1).strip()
        return text

    def _parse_llm_json(self, raw: str) -> RagLLMOutput:
        cleaned = self._strip_json_fence(raw)
        data = json.loads(cleaned)
        if not isinstance(data, dict):
            raise ValueError("JSON root must be an object")
        return RagLLMOutput.model_validate(data)

    async def run_rag(
        self,
        *,
        query: str,
        llm: LLMClient,
        request_id: str,
    ) -> tuple[RagResponse, dict[str, Any]]:
        """Returns response and a dict of log fields (decision, scores, chunk_ids)."""
        top_k = self._settings.rag_top_k
        min_sim = self._settings.rag_min_similarity

        scored = self._retriever.retrieve(query, top_k=top_k)
        relevant = [s for s in scored if s.score >= min_sim]

        if not relevant:
            best = scored[0].score if scored else 0.0
            log = {
                "decision": "no_relevant_context",
                "best_score": best,
                "threshold": min_sim,
                "chunk_ids": [],
                "top_scores": [round(s.score, 4) for s in scored[:5]],
            }
            return (
                RagResponse(
                    answer=FALLBACK_MESSAGE,
                    grounded=False,
                    confidence=None,
                    sources=[],
                    fallback_reason="no_relevant_context",
                    request_id=request_id,
                ),
                log,
            )

        context_block = self._build_context_block(relevant)
        messages = [
            {"role": "system", "content": self._system_prompt()},
            {"role": "user", "content": self._user_prompt(query, context_block)},
        ]
        model_name = getattr(llm, "model", "unknown")
        raw = await llm.complete(messages)

        sources = [
            RagSource(
                doc_id=s.chunk.doc_id,
                chunk_id=s.chunk.chunk_id,
                title=s.chunk.title,
                section=s.chunk.section,
                score=round(s.score, 4),
                excerpt=(s.chunk.text[:400] + "…") if len(s.chunk.text) > 400 else s.chunk.text,
            )
            for s in relevant
        ]

        try:
            parsed = self._parse_llm_json(raw)
        except (json.JSONDecodeError, ValidationError, ValueError, TypeError) as e:
            log = {
                "decision": "parse_error",
                "error": str(e),
                "chunk_ids": [s.chunk.chunk_id for s in relevant],
                "top_scores": [round(s.score, 4) for s in relevant],
                "model": model_name,
                "threshold": min_sim,
            }
            return (
                RagResponse(
                    answer=FALLBACK_MESSAGE,
                    grounded=False,
                    confidence=None,
                    sources=sources,
                    fallback_reason="llm_output_invalid",
                    request_id=request_id,
                ),
                log,
            )

        log = {
            "decision": "ok",
            "chunk_ids": [s.chunk.chunk_id for s in relevant],
            "top_scores": [round(s.score, 4) for s in relevant],
            "model": model_name,
            "confidence": parsed.confidence,
            "threshold": min_sim,
        }
        return (
            RagResponse(
                answer=parsed.answer.strip(),
                grounded=True,
                confidence=round(parsed.confidence, 4),
                sources=sources,
                fallback_reason=None,
                request_id=request_id,
            ),
            log,
        )
