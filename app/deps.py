from fastapi import Request

from app.config import Settings
from app.services.llm.protocol import LLMClient
from app.services.rag.rag_service import RagService


def get_request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "unknown")


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_llm(request: Request) -> LLMClient:
    return request.app.state.llm


def get_rag_service(request: Request) -> RagService:
    return request.app.state.rag_service
