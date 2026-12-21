"""Rotas da API."""

from typing import Annotated

from app.config import Settings
from app.dependencies import obter_agente, obter_banco, obter_settings
from app.errors import BancoIndisponivel
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.agent.agent import AgenteSQL
from app.model.schemas import (
    ConsultaRequest,
    ConsultaResponse,
    ErroResponse,
    EsquemaResponse,
    HealthResponse,
)
from app.repository.database import Banco

router = APIRouter()


@router.post(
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


@router.get(
    "/api/v1/esquema",
    response_model=EsquemaResponse,
    tags=["Text-to-SQL"],
    summary="Tabelas, colunas e relacionamentos",
    responses={503: {"model": ErroResponse}},
)
def esquema(banco: Annotated[Banco, Depends(obter_banco)]):
    return {"tabelas": banco.esquema()}


@router.get(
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
