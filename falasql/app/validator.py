"""Extração e validação estática do SQL gerado pelo modelo."""

import re

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from app.errors import SQLInvalido

_PROIBIDOS = (
    exp.Insert, exp.Update, exp.Delete, exp.Merge, exp.Create, exp.Drop, exp.Alter,
    exp.Command, exp.Pragma, exp.Attach, exp.Detach, exp.Into,
)


def extrair_sql(texto: str) -> str:
    """Remove raciocínio, markdown e texto em volta da consulta."""
    texto = re.sub(r"<think>.*?</think>", "", texto, flags=re.DOTALL | re.IGNORECASE)
    bloco = re.search(r"```(?:\w+)?\s*\n?(.*?)```", texto, re.DOTALL)
    if bloco:
        texto = bloco.group(1)
    else:
        inicio = re.search(r"^\s*(?:SELECT|WITH)\b", texto, re.IGNORECASE | re.MULTILINE)
        if inicio:
            texto = texto[inicio.start():]
    return texto.strip().rstrip(";").strip()


def ignora_status(sql: str) -> bool:
    """Diz se a consulta lê pedidos sem considerar o status (e, portanto, inclui cancelados)."""
    raiz = sqlglot.parse_one(sql, dialect="sqlite")
    usa_pedidos = any(t.name.lower() == "pedidos" for t in raiz.find_all(exp.Table))
    return usa_pedidos and not any(c.name.lower() == "status" for c in raiz.find_all(exp.Column))


def validar_sql(sql: str, tabelas: set[str]) -> list[str]:
    """Garante uma única consulta de leitura sobre tabelas conhecidas; devolve as usadas."""
    if not sql:
        raise SQLInvalido("O modelo não retornou uma consulta SQL.")
    try:
        instrucoes = [i for i in sqlglot.parse(sql, dialect="sqlite") if i is not None]
    except SqlglotError as erro:
        raise SQLInvalido("A consulta tem erro de sintaxe SQL.") from erro

    if len(instrucoes) != 1:
        raise SQLInvalido("A resposta deve conter exatamente uma instrução SQL.")
    raiz = instrucoes[0]
    if not isinstance(raiz, exp.Query) or raiz.find(*_PROIBIDOS):
        raise SQLInvalido("Somente consultas de leitura (SELECT) são permitidas.")

    # O SQLite compara datas como texto: '01-12-2026' não falha, só devolve resultado errado.
    for literal in raiz.find_all(exp.Literal):
        if literal.is_string and re.match(r"\d{1,2}[-/]\d{1,2}([-/]|$)", literal.this):
            raise SQLInvalido(f"Data '{literal.this}' fora do formato 'YYYY-MM-DD' usado no banco.")

    conhecidas = {t.lower(): t for t in tabelas}
    ctes = {cte.alias.lower() for cte in raiz.find_all(exp.CTE)}
    usadas: set[str] = set()
    for tabela in raiz.find_all(exp.Table):
        nome = tabela.name.lower()
        if nome in ctes and not tabela.db:
            continue
        if nome not in conhecidas or tabela.db.lower() not in ("", "main"):
            raise SQLInvalido(f"A tabela '{tabela.name}' não existe no banco.")
        usadas.add(conhecidas[nome])
    return sorted(usadas)
