from datetime import date

import pytest

from app.agent.agent import AvaliacaoQA, Interpretacao
from app.agent.seed import criar_banco
from app.repository.database import Banco

HOJE = date(2026, 12, 21)


class LLMFalso:
    """Devolve respostas programadas e registra os SQLs pedidos."""

    def __init__(self, sqls, qa=None, interpretacao=None):
        self.sqls = list(sqls)
        self.qa = list(qa or [])
        self.interpretacao = interpretacao or Interpretacao(
            interpretacao="ok", tabelas=["clientes"], respondivel=True, altera_dados=False
        )
        self.prompts_geracao = []

    def texto(self, sistema, usuario):
        if "Escreva apenas a consulta" in usuario:
            self.prompts_geracao.append(usuario)
            return self.sqls.pop(0)
        return "recomendação do DBA" if "DBA" in usuario else "resposta final"

    def estruturado(self, sistema, usuario, modelo):
        if modelo is Interpretacao:
            return self.interpretacao
        return self.qa.pop(0) if self.qa else AvaliacaoQA(aprovada=True)


@pytest.fixture
def banco(tmp_path):
    caminho = tmp_path / "teste.db"
    criar_banco(caminho, hoje=HOJE)
    return Banco(caminho, max_linhas=10, timeout=0.5)
