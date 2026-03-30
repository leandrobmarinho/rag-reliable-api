# rag-reliable-api

Minimal, production-inspired **internal knowledge assistant** for engineering and security documentation. It exposes direct LLM chat (`POST /chat`) and **grounded** RAG (`POST /rag`) over a tiny local Markdown knowledge base, with TF–IDF retrieval, similarity thresholds, structured JSON from the model, structured logging, and a mock LLM mode for offline use.

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- Docs: [http://localhost:8000/docs](http://localhost:8000/docs)
- Health: `GET /health`
- Set `LLM_PROVIDER=openai` and `OPENAI_API_KEY` for real completions; otherwise **mock** mode is used.

```bash
pytest
```

---

## 60-second explanation

This service answers **internal** questions from a **small curated** set of Markdown notes. `POST /chat` calls an LLM directly (good for general questions, **not** grounded in your KB). `POST /rag` **retrieves** relevant chunks with TF–IDF, applies a **minimum similarity threshold**, and only then asks the LLM to return **strict JSON** (`answer`, `confidence`). If nothing passes the threshold—or the model output is not valid JSON—we return a **fixed fallback sentence** and log the decision. Every request gets an `X-Request-ID`, and logs include latency and retrieval metadata for a credible observability story without extra infrastructure.

---

## Two-minute architecture

**Components:** FastAPI routes (`[app/api/routes.py](app/api/routes.py)`) stay thin. **RAG** (`[app/services/rag/](app/services/rag/)`) loads Markdown + YAML frontmatter from `[data/](data/)`, splits into **section-based chunks**, builds a **TF–IDF** matrix, and retrieves top‑k with cosine similarity. **RagService** applies `RAG_MIN_SIMILARITY`; if no chunk qualifies, it **does not** call the LLM for a “creative” answer—it returns the grounded fallback. If chunks qualify, it sends **only that context** in the prompt and parses **Pydantic-validated** JSON. **LLM** (`[app/services/llm/](app/services/llm/)`) is behind a small protocol: **mock** for CI/demo, **OpenAI-compatible HTTP** for production-like use. **Logging** (`[app/utils/logging.py](app/utils/logging.py)`) emits JSON lines with `request_id`, `latency_ms`, `decision`, and chunk ids.

`**/chat` flow:** middleware assigns `request_id` → validate body → `LLMClient.complete` → log latency → response.

`**/rag` flow:** middleware → retrieve → threshold gate → (optional) LLM with JSON contract → validate → attach **server-side** `sources` (scores, excerpts) → log retrieval and decision.

### Diagrams

High-level placement of the moving parts (middleware, routes, services, data):

```mermaid
flowchart LR
  subgraph clientLayer [Client]
    C[HTTP client]
  end
  subgraph apiLayer [FastAPI app]
    MW[RequestIdMiddleware]
    R[routes.py]
  end
  subgraph servicesLayer [Services]
    LLM[LLMClient]
    RS[RagService]
    RET[TfidfRetriever]
  end
  subgraph dataLayer [On disk]
    KB[data/*.md]
  end
  C --> MW --> R
  R -->|POST /chat| LLM
  R -->|POST /rag| RS
  RS --> RET
  RET --> KB
  RS --> LLM
```

`POST /chat`: one straight path from the HTTP layer to the LLM (no retrieval).

```mermaid
flowchart TB
  subgraph chatPath [POST /chat]
    A[Incoming JSON: message] --> B[Attach X-Request-ID]
    B --> C[Validate ChatRequest]
    C --> D[LLMClient.complete system + user]
    D --> E[ChatResponse + log latency_ms]
  end
```

`POST /rag`: retrieval first; the LLM runs only when at least one chunk clears the similarity threshold. Invalid model JSON still returns a safe fallback (with `sources` populated when chunks were retrieved).

```mermaid
flowchart TB
  subgraph ragPath [POST /rag]
    Q[Incoming JSON: query] --> ID[Attach X-Request-ID]
    ID --> TF[TfidfRetriever: top-k cosine scores]
    TF --> G{Any chunk score >= RAG_MIN_SIMILARITY?}
    G -->|no| F1[Grounded fallback text]
    F1 --> L1[Log decision: no_relevant_context]
    G -->|yes| P[Prompt with CONTEXT snippets only]
    P --> LM[LLM returns JSON string]
    LM --> V{Parse RagLLMOutput Pydantic model?}
    V -->|no| F2[Grounded fallback + sources from retriever]
    F2 --> L2[Log decision: parse_error]
    V -->|yes| OK[RagResponse grounded + server sources]
    OK --> L3[Log decision: ok]
  end
```

---

## File-by-file overview


| Path                                                                 | Role                                                                                    |
| -------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| `[app/main.py](app/main.py)`                                         | FastAPI app, lifespan (load KB, build retriever, LLM factory), middleware, startup logs |
| `[app/config.py](app/config.py)`                                     | `pydantic-settings` for env (`LLM_PROVIDER`, `OPENAI_*`, `RAG_*`, `KNOWLEDGE_BASE_DIR`) |
| `[app/deps.py](app/deps.py)`                                         | Request helpers: `request_id`, `settings`, `llm`, `rag_service` from `app.state`        |
| `[app/api/routes.py](app/api/routes.py)`                             | `GET /health`, `POST /chat`, `POST /rag` with timing + structured logs                  |
| `[app/middleware/request_id.py](app/middleware/request_id.py)`       | `X-Request-ID` propagation                                                              |
| `[app/schemas/](app/schemas/)`                                       | Pydantic request/response models (`Chat*`, `Rag*`, `HealthResponse`)                    |
| `[app/services/llm/](app/services/llm/)`                             | `LLMClient` protocol, `MockLLM`, `OpenAICompatibleLLM`, `get_llm_client`                |
| `[app/services/rag/documents.py](app/services/rag/documents.py)`     | Load `data/*.md`, YAML frontmatter, chunk per document                                  |
| `[app/services/rag/chunking.py](app/services/rag/chunking.py)`       | One chunk per `##` section (preamble allowed)                                           |
| `[app/services/rag/retrieval.py](app/services/rag/retrieval.py)`     | `TfidfVectorizer` + cosine similarity                                                   |
| `[app/services/rag/rag_service.py](app/services/rag/rag_service.py)` | Threshold gate, prompts, JSON parse/validate, fallback reasons                          |
| `[app/utils/logging.py](app/utils/logging.py)`                       | JSON log formatter + `log_with_extra`                                                   |
| `[data/*.md](data/)`                                                 | Sample engineering/security notes                                                       |
| `[tests/](tests/)`                                                   | API, chunking, RAG guardrail tests                                                      |


---

## Why each major choice was made

- **FastAPI** — First-class Pydantic validation and OpenAPI docs; async-friendly for LLM HTTP calls; standard for Python API interviews.
- **Markdown + YAML frontmatter in `data/`** — Human-readable, git-friendly, no database migrations; fits a “small internal KB” narrative.
- **Chunking by `##` sections** — Matches how these notes are written; better than arbitrary windows for short structured docs; easy to explain.
- **TF–IDF + cosine** — Lightweight, CPU-only, interpretable; sufficient for ~5–10 small documents; explicit similarity scores for thresholds.
- **Similarity threshold** — Testable guardrail: if retrieval is weak, **do not** synthesize an answer from noise.
- **Structured LLM output (`answer` + `confidence`)** — Parseable and validatable with Pydantic; reduces ambiguous free text compared to unconstrained replies.
- **Server-owned `sources`** — Retrieved chunks and metadata come from the index, not the model, reducing fake citations.
- **Structured JSON logs** — Easy to grep and pipe to log stacks later; includes `request_id` and `latency_ms`.
- **Mock LLM** — Tests and reviewers run without API keys; same interface as OpenAI-compatible HTTP.

---

## Alternatives considered


| Alternative                                 | Trade-off                                                                     |
| ------------------------------------------- | ----------------------------------------------------------------------------- |
| Flask                                       | Fewer batteries; more manual validation/OpenAPI.                              |
| SQLite / vector DB                          | Overkill for a demo KB of a handful of files.                                 |
| Fixed-size chunking only                    | Simpler code, worse boundaries for short sectioned docs.                      |
| `sentence-transformers` / hosted embeddings | Better semantic match, heavier deps and ops; justified when the corpus grows. |
| LLM-only answer (no threshold)              | Fails the “grounded internal KB” story and increases hallucination risk.      |
| RAGAS / judge model                         | Strong offline eval, too heavy for this scope.                                |


---

## Simple hallucination mitigation design

1. **Retrieval gate:** If no chunk has similarity ≥ `RAG_MIN_SIMILARITY`, return the canned fallback; **no LLM** call for a fabricated answer.
2. **Context-only prompt:** System prompt instructs the model to use **only** provided CONTEXT.
3. **Structured output:** Expected JSON is validated with Pydantic (`RagLLMOutput`); invalid JSON → fallback (with retrieved `sources` still attached for transparency when context existed).
4. **Citations from the server:** `RagSource` lists come from retrieval results, not from model-invented paths.

This is **not** formal verification; it is a **practical** stack of gates you can discuss in an interview.

---

## Likely interview questions (with short answers)

**Why TF–IDF instead of embeddings?**  
For a tiny controlled corpus, lexical retrieval is fast to run and easy to reason about; we still gate on score. Embeddings are the natural upgrade when synonymy and scale matter.

**Why section chunking?**  
These documents are short and structured with `##` headings; section chunks align with human intent better than random token windows.

**What if the LLM ignores the prompt?**  
We reduce risk with retrieval threshold + JSON validation + conservative fallbacks; full guarantees need monitoring, evals, and possibly smaller models or constrained decoding.

**Why `/chat` at all?**  
It shows you understand **when not to use RAG**—general questions or brainstorming—and keeps the API honest about “ungrounded” replies.

**How would you scale this?**  
Batch or online embedding index, vector DB, better chunking, caching, auth, rate limits, and tracing—incrementally.

---

## API summary


| Method | Path      | Description                                                              |
| ------ | --------- | ------------------------------------------------------------------------ |
| GET    | `/health` | Liveness                                                                 |
| POST   | `/chat`   | Direct LLM (`message`, optional `model`)                                 |
| POST   | `/rag`    | Grounded RAG (`query`); returns `sources`, `grounded`, `fallback_reason` |


## Environment variables

See `[.env.example](.env.example)`.