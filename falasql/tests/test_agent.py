from datetime import date

import pytest
from app.errors import PerguntaNaoRespondivel, SQLNaoObtido
from tests.conftest import LLMFalso

from app.agent.agent import (
    AgenteSQL,
    AvaliacaoQA,
    Interpretacao,
    _formatar,
    _periodos,
)

BOM = "SELECT nome FROM clientes ORDER BY cliente_id LIMIT 2"
REPROVA = AvaliacaoQA(aprovada=False, problemas="limite errado")


def test_fluxo_feliz(banco):
    saida = AgenteSQL(LLMFalso([BOM]), banco).responder("primeiros clientes")
    assert saida["linhas"] == [["Ana Souza"], ["Bruno Lima"]]
    assert saida["aprovada"] and saida["revisoes"] == 0 and saida["avisos"] == []
    assert saida["tabelas"] == ["clientes"] and saida["resposta"] == "resposta final"


@pytest.mark.parametrize("ruim", ["DROP TABLE clientes", "SELECT inexistente FROM clientes"])
def test_corrige_sql_invalido(banco, ruim):
    llm = LLMFalso([ruim, BOM])
    saida = AgenteSQL(llm, banco).responder("x")
    assert saida["revisoes"] == 1 and saida["aprovada"]
    assert ruim in llm.prompts_geracao[1] and "recomendação do DBA" in llm.prompts_geracao[1]


def test_corrige_apos_reprovacao_do_qa(banco):
    saida = AgenteSQL(LLMFalso([BOM, BOM], qa=[REPROVA]), banco).responder("x")
    assert saida["revisoes"] == 1 and saida["aprovada"]


def test_qa_reprova_sempre_executa_com_aviso(banco):
    saida = AgenteSQL(LLMFalso([BOM] * 3, qa=[REPROVA] * 3), banco).responder("x")
    assert saida["revisoes"] == 2 and not saida["aprovada"]
    assert "limite errado" in saida["avisos"][0] and saida["total_linhas"] == 2


def test_nunca_executa_sql_inseguro(banco, monkeypatch):
    monkeypatch.setattr(banco, "executar", lambda _: pytest.fail("não deveria executar"))
    llm = LLMFalso(["DELETE FROM clientes"] * 5)
    with pytest.raises(SQLNaoObtido):
        AgenteSQL(llm, banco, max_revisoes=1).responder("x")
    assert len(llm.sqls) == 3


def test_pergunta_fora_do_dominio_nao_gera_sql(banco):
    llm = LLMFalso([], interpretacao=Interpretacao(
        interpretacao="", tabelas=[], respondivel=False, altera_dados=False, motivo="sem dados de clima"
    ))
    with pytest.raises(PerguntaNaoRespondivel, match="clima"):
        AgenteSQL(llm, banco).responder("vai chover?")


def test_pedido_de_alteracao_encerra_cedo(banco):
    llm = LLMFalso([], interpretacao=Interpretacao(
        interpretacao="", tabelas=["pedidos"], respondivel=True, altera_dados=True
    ))
    with pytest.raises(PerguntaNaoRespondivel, match="só consulta"):
        AgenteSQL(llm, banco).responder("apague os pedidos")


def test_formata_decimais():
    assert _formatar(3369300.0) == "3.369.300,00"
    assert _formatar(3) == 3 and _formatar(None) is None


def test_periodos():
    texto = _periodos(date(2026, 3, 31))
    assert "este mês: BETWEEN '2026-03-01' AND '2026-03-31'" in texto
    assert "mês passado: BETWEEN '2026-02-01' AND '2026-02-28'" in texto
    assert "ano passado: BETWEEN '2025-01-01' AND '2025-12-31'" in texto


def test_exige_filtro_de_cancelados(banco):
    sem_filtro = "SELECT COUNT(*) FROM pedidos"
    llm = LLMFalso([sem_filtro, sem_filtro + " WHERE status != 'cancelado'"])
    saida = AgenteSQL(llm, banco).responder("quantos pedidos?")
    assert saida["revisoes"] == 1 and saida["linhas"][0][0] < 600

    saida = AgenteSQL(LLMFalso([sem_filtro]), banco).responder("quantos pedidos, incluindo cancelados?")
    assert saida["revisoes"] == 0 and saida["linhas"] == [[600]]
