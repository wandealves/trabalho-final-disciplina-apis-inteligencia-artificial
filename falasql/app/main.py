"""Aplicação FastAPI: inicialização e tratamento de erros. As rotas ficam em endpoints.py."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.dependencies import obter_settings
from app.errors import ErroFalaSQL
from app.agent.seed import criar_banco
from app.api.endpoints import router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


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
app.include_router(router)


@app.exception_handler(ErroFalaSQL)
async def tratar_erro(_: Request, erro: ErroFalaSQL) -> JSONResponse:
    return JSONResponse(
        status_code=erro.status,
        content={"erro": {"codigo": erro.codigo, "mensagem": erro.mensagem, "detalhes": erro.detalhes}},
    )
