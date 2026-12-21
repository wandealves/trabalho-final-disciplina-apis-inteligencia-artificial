"""Objetos compartilhados entre requisições, injetados nas rotas."""

from functools import lru_cache

from app.agent import AgenteSQL
from app.config import Settings
from app.database import Banco
from app.llm import criar_llm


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
