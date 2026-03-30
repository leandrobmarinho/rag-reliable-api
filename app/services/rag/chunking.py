import hashlib

from app.services.rag.types import Chunk

_MAX_CHARS = 4000


def _make_chunk_id(doc_id: str, section: str | None, text: str) -> str:
    h = hashlib.sha256(f"{doc_id}|{section or ''}|{text[:200]}".encode()).hexdigest()[:12]
    sec = (section or "intro").replace(" ", "_")[:40]
    return f"{doc_id}__{sec}__{h}"


def _truncate(text: str) -> str:
    if len(text) <= _MAX_CHARS:
        return text
    return text[: _MAX_CHARS] + "\n…[truncated]"


def chunk_document(doc_id: str, title: str, body: str) -> list[Chunk]:
    """One chunk per ## section; preamble before first ## is its own chunk."""
    lines = body.splitlines()
    sections: list[tuple[str | None, list[str]]] = []
    current_title: str | None = None
    current_lines: list[str] = []

    def flush() -> None:
        nonlocal current_title, current_lines
        if not current_lines and current_title is None:
            return
        text = "\n".join(current_lines).strip()
        if text:
            sections.append((current_title, current_lines.copy()))
        current_lines = []

    for line in lines:
        if line.startswith("## ") and not line.startswith("###"):
            flush()
            current_title = line[3:].strip()
            current_lines = []
        else:
            current_lines.append(line)
    flush()

    if not sections:
        text = _truncate(body.strip())
        if not text:
            return []
        cid = _make_chunk_id(doc_id, None, text)
        return [Chunk(chunk_id=cid, doc_id=doc_id, title=title, section=None, text=text)]

    out: list[Chunk] = []
    for sec_title, sec_lines in sections:
        text = _truncate("\n".join(sec_lines).strip())
        if not text:
            continue
        cid = _make_chunk_id(doc_id, sec_title, text)
        out.append(
            Chunk(
                chunk_id=cid,
                doc_id=doc_id,
                title=title,
                section=sec_title,
                text=text,
            )
        )
    return out
