import pytest
from app.errors import SQLInvalido

from app.model.validator import extrair_sql, ignora_status, validar_sql

TABELAS = {"clientes", "pedidos"}


@pytest.mark.parametrize("texto", [
    "SELECT 1;",
    "```sql\nSELECT 1;\n```",
    "```\nSELECT 1\n```",
    "Aqui está:\nSELECT 1;",
    "<think>usar DROP?</think>SELECT 1",
])
def test_extrai_sql(texto):
    assert extrair_sql(texto) == "SELECT 1"


@pytest.mark.parametrize("sql,usadas", [
    ("SELECT * FROM clientes", ["clientes"]),
    ("SELECT * FROM Clientes c JOIN pedidos p USING (cliente_id)", ["clientes", "pedidos"]),
    ("WITH t AS (SELECT * FROM pedidos) SELECT * FROM t", ["pedidos"]),
    ("SELECT nome FROM clientes UNION SELECT status FROM pedidos", ["clientes", "pedidos"]),
])
def test_aceita_leitura(sql, usadas):
    assert validar_sql(sql, TABELAS) == usadas


@pytest.mark.parametrize("sql", [
    "",
    "DROP TABLE clientes",
    "DELETE FROM clientes",
    "UPDATE clientes SET nome = 'x'",
    "INSERT INTO clientes VALUES (1)",
    "WITH t AS (SELECT 1) DELETE FROM clientes",
    "CREATE TABLE x AS SELECT * FROM clientes",
    "PRAGMA table_info(clientes)",
    "ATTACH DATABASE 'x.db' AS x",
    "VACUUM INTO 'copia.db'",
    "SELECT 1; DROP TABLE clientes",
    "SELECT 1; SELECT 2",
    "SELECT * FROM funcionarios",
    "SELECT * FROM sqlite_master",
    "SELECT * FROM pragma_table_info('clientes')",
    "SELECT * FROM outro.clientes",
    "não sei responder",
    "SELECT * FROM pedidos WHERE data_pedido >= '01-12-2026'",
    "SELECT * FROM pedidos WHERE data_pedido >= '01-01-' || strftime('%Y', 'now')",
])
def test_recusa(sql):
    with pytest.raises(SQLInvalido):
        validar_sql(sql, TABELAS)


@pytest.mark.parametrize("sql,esperado", [
    ("SELECT COUNT(*) FROM pedidos", True),
    ("SELECT COUNT(*) FROM pedidos p WHERE p.status != 'cancelado'", False),
    ("SELECT status, COUNT(*) FROM pedidos GROUP BY status", False),
    ("SELECT * FROM clientes", False),
])
def test_ignora_status(sql, esperado):
    assert ignora_status(sql) is esperado
