from app.services.rag.chunking import chunk_document


def test_chunk_by_sections() -> None:
    body = """Intro line before header.

## First

Content one.

## Second

Content two.
"""
    chunks = chunk_document("doc1", "Title", body)
    assert len(chunks) >= 2
    titles = {c.section for c in chunks}
    assert "First" in titles or any("Content one" in c.text for c in chunks)


def test_single_chunk_when_no_headers() -> None:
    body = "Just prose without section headers."
    chunks = chunk_document("doc2", "T", body)
    assert len(chunks) == 1
    assert chunks[0].section is None
