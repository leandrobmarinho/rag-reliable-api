from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=8000)
    model: str | None = Field(default=None, description="Override default chat model")


class ChatResponse(BaseModel):
    reply: str
    model: str
    request_id: str
