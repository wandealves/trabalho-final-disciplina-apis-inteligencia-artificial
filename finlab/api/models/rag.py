from pydantic import BaseModel, Field


class RagRequest(BaseModel):
    query: str
    limit: int = 3
    ticker: str | None = Field(default=None, description="Restringe a busca a uma empresa, ex.: AAPL")


class RagResponse(BaseModel):
    query: str
    answer: str
    metadata: list[dict]
