from pydantic import BaseModel, Field, model_validator


class RagRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=4000)


class RagSource(BaseModel):
    doc_id: str
    chunk_id: str
    title: str
    section: str | None = None
    score: float = Field(..., ge=0.0, le=1.0)
    excerpt: str = Field(..., max_length=500)


class RagResponse(BaseModel):
    answer: str
    grounded: bool
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    sources: list[RagSource]
    fallback_reason: str | None = None
    request_id: str

    @model_validator(mode="after")
    def sources_match_grounded(self) -> "RagResponse":
        if self.grounded and not self.sources:
            raise ValueError("When grounded is true, sources must be non-empty")
        return self
