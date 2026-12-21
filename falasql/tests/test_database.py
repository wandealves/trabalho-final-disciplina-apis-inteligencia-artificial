import pytest
from app.errors import BancoIndisponivel, SQLInvalido, TempoExcedido

from app.agent.seed import criar_banco
from app.repository.database import Banco

INFINITA = "WITH RECURSIVE t(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM t) SELECT MAX(n) FROM t"


def test_esquema(banco):
    tabelas = {t["nome"]: t for t in banco.esquema()}
    assert set(tabelas) == {"produtos", "filiais", "clientes", "pedidos", "itens_pedido"}
    assert {r["tabela_referenciada"] for r in tabelas["pedidos"]["relacionamentos"]} == {"clientes", "filiais"}


def test_dados_cobrem_ate_hoje(banco):
    total, inicio, fim = banco.executar(
        "SELECT COUNT(*), MIN(data_pedido), MAX(data_pedido) FROM pedidos"
    ).linhas[0]
    assert total == 600
    assert inicio >= "2025-12-22" and "2026-12-01" <= fim <= "2026-12-21"


def test_limite_de_linhas(banco):
    resultado = banco.executar("SELECT * FROM pedidos")
    assert len(resultado.linhas) == 10 and resultado.truncado
    assert not banco.executar("SELECT * FROM pedidos LIMIT 10").truncado


@pytest.mark.parametrize("sql", [
    "DELETE FROM pedidos", "DROP TABLE pedidos", "CREATE TABLE x (a)", "SELECT 1; SELECT 2",
    "SELECT coluna_errada FROM pedidos", "SELECT zeroblob(100000000)",
])
def test_banco_recusa_mesmo_sem_validador(banco, sql):
    with pytest.raises(SQLInvalido):
        banco.executar(sql)


def test_attach_nao_cria_arquivo(banco, tmp_path):
    alvo = tmp_path / "novo.db"
    with pytest.raises(SQLInvalido):
        banco.executar(f"ATTACH DATABASE '{alvo}' AS x")
    assert not alvo.exists()


def test_timeout(banco):
    with pytest.raises(TempoExcedido):
        banco.executar(INFINITA)


def test_compilar_nao_executa(banco):
    banco.compilar(INFINITA)
    with pytest.raises(SQLInvalido):
        banco.compilar("SELECT coluna_errada FROM pedidos")


def test_banco_ausente(tmp_path):
    with pytest.raises(BancoIndisponivel):
        Banco(tmp_path / "nada.db").esquema()


def test_seed_so_sobrescreve_com_recriar(banco):
    assert criar_banco(banco.caminho) is False
    assert criar_banco(banco.caminho, recriar=True) is True
