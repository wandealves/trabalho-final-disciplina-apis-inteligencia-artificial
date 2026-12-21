from pydantic import BaseModel, Field


class RagRequest(BaseModel):
    query: str = Field(description="Pergunta em linguagem natural", examples=["What are the main risks for Apple?"])
    limit: int = 3
    ticker: str | None = Field(default=None, description="Restringe a busca a uma empresa", examples=["AAPL"])


class RagResponse(BaseModel):
    query: str
    answer: str
    metadata: list[dict]
