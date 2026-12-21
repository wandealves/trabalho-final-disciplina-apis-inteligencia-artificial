"""Acesso ao modelo de linguagem, independente do provedor."""

import logging
from collections.abc import Callable
from typing import Protocol, TypeVar

import groq
import httpx
from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel

from app.config import Settings
from app.errors import ErroFalaSQL, ErroLLM, LLMNaoConfigurado, TempoExcedido

logger = logging.getLogger(__name__)
M = TypeVar("M", bound=BaseModel)
T = TypeVar("T")


class LLM(Protocol):
    def texto(self, sistema: str, usuario: str) -> str: ...

    def estruturado(self, sistema: str, usuario: str, modelo: type[M]) -> M: ...


class LLMLangChain:
    def __init__(self, chat: BaseChatModel):
        self._chat = chat

    def texto(self, sistema: str, usuario: str) -> str:
        return self._chamar(lambda: self._chat.invoke([("system", sistema), ("human", usuario)]).text)

    def estruturado(self, sistema: str, usuario: str, modelo: type[M]) -> M:
        resposta = self._chamar(
            lambda: self._chat.with_structured_output(modelo).invoke(
                [("system", sistema), ("human", usuario)]
            )
        )
        if not isinstance(resposta, modelo):
            raise ErroLLM("O modelo de linguagem respondeu em formato inesperado.")
        return resposta

    @staticmethod
    def _chamar(funcao: Callable[[], T]) -> T:
        try:
            return funcao()
        except ErroFalaSQL:
            raise
        except (groq.APITimeoutError, httpx.TimeoutException) as erro:
            raise TempoExcedido("O modelo de linguagem excedeu o tempo limite.") from erro
        except Exception as erro:  # cada provedor tem sua própria hierarquia de exceções
            logger.exception("Falha na chamada ao modelo de linguagem")
            raise ErroLLM("Falha ao chamar o modelo de linguagem.") from erro


def criar_llm(settings: Settings) -> LLM:
    if settings.llm_provider == "groq":
        chave = settings.groq_api_key.get_secret_value()
        if not chave:
            raise LLMNaoConfigurado("Defina GROQ_API_KEY no .env ou use LLM_PROVIDER=ollama.")
        from langchain_groq import ChatGroq

        return LLMLangChain(
            ChatGroq(
                model=settings.groq_model,
                api_key=chave,
                temperature=0,
                timeout=settings.llm_timeout_segundos,
                max_retries=2,
            )
        )

    from langchain_ollama import ChatOllama

    return LLMLangChain(
        ChatOllama(
            model=settings.ollama_model,
            base_url=settings.ollama_base_url,
            temperature=0,
            num_ctx=settings.ollama_num_ctx,
            client_kwargs={"timeout": settings.llm_timeout_segundos},
        )
    )
