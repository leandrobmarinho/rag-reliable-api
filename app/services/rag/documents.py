from pathlib import Path

import yaml

from app.services.rag.chunking import chunk_document
from app.services.rag.types import Chunk


def parse_frontmatter(raw: str) -> tuple[dict, str]:
    """Split YAML frontmatter from markdown body."""
    if not raw.startswith("---"):
        return {}, raw.strip()
    parts = raw.split("---", 2)
    if len(parts) < 3:
        return {}, raw.strip()
    meta = yaml.safe_load(parts[1]) or {}
    body = parts[2].strip()
    return meta, body


def load_knowledge_dir(base: Path) -> list[Chunk]:
    if not base.is_dir():
        raise FileNotFoundError(f"Knowledge base not found: {base}")
    chunks: list[Chunk] = []
    for path in sorted(base.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(raw)
        doc_id = str(meta.get("id") or path.stem)
        title = str(meta.get("title") or path.stem)
        chunks.extend(chunk_document(doc_id=doc_id, title=title, body=body))
    return chunks
