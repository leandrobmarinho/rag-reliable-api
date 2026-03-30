import logging
import time

from fastapi import APIRouter, Request

from app.deps import get_llm, get_rag_service, get_request_id, get_settings
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.common import HealthResponse
from app.schemas.rag import RagRequest, RagResponse
from app.utils.logging import log_with_extra

router = APIRouter()
logger = logging.getLogger("app.api")


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.post("/chat", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    request: Request,
) -> ChatResponse:
    request_id = get_request_id(request)
    settings = get_settings(request)
    llm = get_llm(request)
    t0 = time.perf_counter()
    model = body.model or settings.openai_chat_model
    messages = [
        {
            "role": "system",
            "content": "You are a helpful assistant for software and security topics.",
        },
        {"role": "user", "content": body.message},
    ]
    reply = await llm.complete(messages, model=model)
    latency_ms = int((time.perf_counter() - t0) * 1000)
    log_with_extra(
        logger,
        logging.INFO,
        "chat_completed",
        request_id=request_id,
        route="/chat",
        latency_ms=latency_ms,
        decision="ok",
        model=model,
    )
    return ChatResponse(reply=reply, model=model, request_id=request_id)


@router.post("/rag", response_model=RagResponse)
async def rag(
    body: RagRequest,
    request: Request,
) -> RagResponse:
    request_id = get_request_id(request)
    rag_service = get_rag_service(request)
    llm = get_llm(request)
    t0 = time.perf_counter()
    response, extra = await rag_service.run_rag(query=body.query, llm=llm, request_id=request_id)
    latency_ms = int((time.perf_counter() - t0) * 1000)
    log_with_extra(
        logger,
        logging.INFO,
        "rag_completed",
        request_id=request_id,
        route="/rag",
        latency_ms=latency_ms,
        retrieved_chunk_ids=extra.get("chunk_ids", []),
        top_scores=extra.get("top_scores", []),
        decision=extra.get("decision", "unknown"),
        model=extra.get("model"),
        confidence=extra.get("confidence"),
        threshold=extra.get("threshold"),
        best_score=extra.get("best_score"),
        error=extra.get("error"),
    )
    return response
