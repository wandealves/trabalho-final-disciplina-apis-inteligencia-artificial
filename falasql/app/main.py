import logging
from contextlib import asynccontextmanager
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from app.agent import AgenteSQL
from app.config import Settings
from app.database import Banco
from app.errors import BancoIndisponivel, ErroFalaSQL
from app.llm import criar_llm
from app.schemas import (
    ConsultaRequest, ConsultaResponse, ErroResponse, EsquemaResponse, HealthResponse,
)
from app.seed import criar_banco

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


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


@asynccontextmanager
async def lifespan(_: FastAPI):
    caminho = obter_settings().database_path
    if criar_banco(caminho):
        logger.info("Banco de demonstração criado em %s", caminho)
    yield


app = FastAPI(
    title="FalaSQL",
    description="Pergunte em linguagem natural; o agente gera, valida e executa o SQL e explica o resultado.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.exception_handler(ErroFalaSQL)
async def tratar_erro(_: Request, erro: ErroFalaSQL) -> JSONResponse:
    return JSONResponse(
        status_code=erro.status,
        content={"erro": {"codigo": erro.codigo, "mensagem": erro.mensagem, "detalhes": erro.detalhes}},
    )


@app.post(
    "/api/v1/consultas",
    response_model=ConsultaResponse,
    tags=["Text-to-SQL"],
    summary="Responde a uma pergunta consultando o banco",
    responses={
        422: {"description": "Entrada inválida, pergunta não respondível ou SQL válido não obtido"},
        502: {"model": ErroResponse, "description": "Falha no modelo de linguagem"},
        503: {"model": ErroResponse, "description": "LLM não configurado ou banco indisponível"},
        504: {"model": ErroResponse, "description": "Tempo excedido"},
    },
)
def consultar(corpo: ConsultaRequest, agente: Annotated[AgenteSQL, Depends(obter_agente)]):
    return agente.responder(corpo.pergunta)


@app.get(
    "/api/v1/esquema",
    response_model=EsquemaResponse,
    tags=["Text-to-SQL"],
    summary="Tabelas, colunas e relacionamentos",
    responses={503: {"model": ErroResponse}},
)
def esquema(banco: Annotated[Banco, Depends(obter_banco)]):
    return {"tabelas": banco.esquema()}


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["Operação"],
    summary="Estado do serviço",
    responses={503: {"model": HealthResponse}},
)
def health(
    settings: Annotated[Settings, Depends(obter_settings)],
    banco: Annotated[Banco, Depends(obter_banco)],
):
    try:
        banco_ok = bool(banco.esquema())
    except BancoIndisponivel:
        banco_ok = False
    corpo = HealthResponse(
        status="ok" if banco_ok else "indisponivel",
        banco="ok" if banco_ok else "indisponivel",
        provedor=settings.llm_provider,
        modelo=settings.modelo,
        llm_configurado=settings.llm_provider == "ollama"
        or bool(settings.groq_api_key.get_secret_value()),
    )
    return JSONResponse(corpo.model_dump(), status_code=200 if banco_ok else 503)
