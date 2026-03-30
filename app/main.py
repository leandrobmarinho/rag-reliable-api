import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.config import Settings
from app.middleware.request_id import RequestIdMiddleware
from app.services.llm.factory import get_llm_client
from app.services.rag.documents import load_knowledge_dir
from app.services.rag.rag_service import RagService
from app.services.rag.retrieval import TfidfRetriever
from app.utils.logging import configure_logging, log_with_extra

logger = logging.getLogger("app.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    settings = Settings()
    app.state.settings = settings

    chunks = load_knowledge_dir(settings.knowledge_base_dir)
    retriever = TfidfRetriever(chunks)
    app.state.retriever = retriever
    app.state.rag_service = RagService(retriever, settings)
    app.state.llm = get_llm_client(settings)

    prov = settings.llm_provider.lower().strip()
    if prov == "openai" and not settings.openai_api_key.strip():
        log_with_extra(
            logger,
            logging.WARNING,
            "startup_llm_fallback",
            decision="mock_missing_openai_key",
            llm_provider=prov,
        )

    log_with_extra(
        logger,
        logging.INFO,
        "startup_complete",
        knowledge_chunks=len(chunks),
        llm_provider=prov,
    )
    yield


app = FastAPI(
    title="Internal knowledge assistant",
    description="Direct chat vs grounded RAG over local engineering docs.",
    lifespan=lifespan,
)
app.add_middleware(RequestIdMiddleware)
app.include_router(router)


@app.get("/")
def root() -> dict[str, str]:
    return {"service": "rag-reliable-api", "docs": "/docs"}
