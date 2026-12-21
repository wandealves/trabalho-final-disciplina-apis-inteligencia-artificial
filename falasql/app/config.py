from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

RAIZ = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=RAIZ / ".env", extra="ignore")

    llm_provider: Literal["groq", "ollama"] = "groq"
    groq_api_key: SecretStr = SecretStr("")
    groq_model: str = "openai/gpt-oss-120b"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5-coder:7b"
    ollama_num_ctx: int = Field(8192, ge=2048)
    llm_timeout_segundos: float = Field(120, gt=0)

    max_revisoes: int = Field(2, ge=0, le=5)
    max_linhas: int = Field(100, ge=1, le=1000)
    sql_timeout_segundos: float = Field(5, gt=0)
    database_path: Path = Path("falasql.db")

    @field_validator("database_path")
    @classmethod
    def _resolver_caminho(cls, valor: Path) -> Path:
        return valor if valor.is_absolute() else RAIZ / valor

    @property
    def modelo(self) -> str:
        return self.groq_model if self.llm_provider == "groq" else self.ollama_model
