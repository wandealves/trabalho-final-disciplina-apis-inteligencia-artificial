"""Objetos compartilhados entre requisições, injetados nas rotas."""

from functools import lru_cache

from app.config import Settings
from app.agent.agent import AgenteSQL
from app.agent.llm import criar_llm
from app.repository.database import Banco


@lru_cache
def obter_settings() -> Settings:
    return Settings()


@lru_cache
def obter_banco() -> Banco:
    s = obter_settings()
    return Banco(s.database_path, s.max_linhas, s.sql_timeout_segundos)


@lru_cache
def obter_agente() -> AgenteSQL:
    s = obter_settings()
    return AgenteSQL(criar_llm(s), obter_banco(), s.max_revisoes)
