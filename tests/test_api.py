def test_health(client) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_request_id_header(client) -> None:
    r = client.get("/health", headers={"X-Request-ID": "test-req-1"})
    assert r.headers.get("X-Request-ID") == "test-req-1"


def test_chat_mock(client) -> None:
    r = client.post("/chat", json={"message": "Hello"})
    assert r.status_code == 200
    data = r.json()
    assert "reply" in data
    assert data["request_id"]


def test_rag_grounded_mock(client) -> None:
    r = client.post("/rag", json={"query": "What is a JWT and how is it signed?"})
    assert r.status_code == 200
    data = r.json()
    assert data["grounded"] is True
    assert data["sources"]
    assert data["answer"]
    assert data["confidence"] is not None


def test_rag_fallback_irrelevant_query(client) -> None:
    from app.config import Settings
    from app.services.rag.rag_service import RagService

    app = client.app
    old_settings = app.state.settings
    old_rag = app.state.rag_service
    try:
        app.state.settings = Settings(
            rag_min_similarity=0.99,
            rag_top_k=3,
            knowledge_base_dir=old_settings.knowledge_base_dir,
        )
        app.state.rag_service = RagService(app.state.retriever, app.state.settings)
        r = client.post("/rag", json={"query": "xyz irrelevant nonsense query zzz"})
        assert r.status_code == 200
        data = r.json()
        assert data["grounded"] is False
        assert data["sources"] == []
        assert data["fallback_reason"] == "no_relevant_context"
        assert "grounded information" in data["answer"].lower()
    finally:
        app.state.settings = old_settings
        app.state.rag_service = old_rag
