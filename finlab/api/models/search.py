from typing import List

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str
    limit: int = 3
    ticker: str | None = Field(default=None, description="Restringe a busca a uma empresa, ex.: AAPL")


class SearchResult(BaseModel):
    score: float
    text: str
    metadata: dict


class SearchResponse(BaseModel):
    results: List[SearchResult]
