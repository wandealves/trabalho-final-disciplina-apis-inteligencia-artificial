"""Leitura do esquema e execução somente leitura no SQLite."""

import sqlite3
import time
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.errors import BancoIndisponivel, SQLInvalido, TempoExcedido

_ACOES_PERMITIDAS = {
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    sqlite3.SQLITE_RECURSIVE,
}
_TAMANHO_MAXIMO_VALOR = 1_000_000


@dataclass
class Resultado:
    colunas: list[str]
    linhas: list[list[Any]]
    truncado: bool


def _autorizar(acao: int, *_: Any) -> int:
    return sqlite3.SQLITE_OK if acao in _ACOES_PERMITIDAS else sqlite3.SQLITE_DENY


class Banco:
    def __init__(self, caminho: Path, max_linhas: int = 100, timeout: float = 5):
        self.caminho = caminho
        self.max_linhas = max_linhas
        self.timeout = timeout

    def _conectar(self) -> sqlite3.Connection:
        try:
            # mode=ro: o SQLite recusa escrita e não cria o arquivo se ele faltar.
            return sqlite3.connect(f"{self.caminho.absolute().as_uri()}?mode=ro", uri=True)
        except sqlite3.Error as erro:
            raise BancoIndisponivel("Não foi possível abrir o banco de dados.") from erro

    def _conectar_restrito(self) -> sqlite3.Connection:
        """Conexão para SQL gerado pelo modelo: só leitura, com limites de tempo e memória."""
        conn = self._conectar()
        conn.set_authorizer(_autorizar)
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, _TAMANHO_MAXIMO_VALOR)
        limite = time.monotonic() + self.timeout
        conn.set_progress_handler(lambda: time.monotonic() > limite, 1000)
        return conn

    def esquema(self) -> list[dict[str, Any]]:
        try:
            with closing(self._conectar()) as conn:
                tabelas = conn.execute(
                    "SELECT name, sql FROM sqlite_master "
                    "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY rowid"
                ).fetchall()
                return [
                    {
                        "nome": nome,
                        "ddl": ddl,
                        "colunas": [
                            {"nome": c[1], "tipo": c[2], "chave_primaria": bool(c[5])}
                            for c in conn.execute(f'PRAGMA table_info("{nome}")')
                        ],
                        "relacionamentos": [
                            {"coluna": f[3], "tabela_referenciada": f[2], "coluna_referenciada": f[4]}
                            for f in conn.execute(f'PRAGMA foreign_key_list("{nome}")')
                        ],
                    }
                    for nome, ddl in tabelas
                ]
        except sqlite3.Error as erro:
            raise BancoIndisponivel("Não foi possível ler o esquema do banco.") from erro

    def compilar(self, sql: str) -> None:
        """Pede ao SQLite que compile a consulta sem executá-la (detecta colunas inexistentes)."""
        self._executar(f"EXPLAIN {sql}", limite_linhas=1)

    def executar(self, sql: str) -> Resultado:
        return self._executar(sql, limite_linhas=self.max_linhas)

    def _executar(self, sql: str, limite_linhas: int) -> Resultado:
        with closing(self._conectar_restrito()) as conn:
            try:
                cursor = conn.execute(sql)
                linhas = cursor.fetchmany(limite_linhas + 1)
            except (sqlite3.Error, sqlite3.Warning) as erro:
                if getattr(erro, "sqlite_errorcode", None) == sqlite3.SQLITE_INTERRUPT:
                    raise TempoExcedido("A consulta ao banco excedeu o tempo limite.") from erro
                raise SQLInvalido(f"O SQLite recusou a consulta: {erro}") from erro
            return Resultado(
                colunas=[c[0] for c in cursor.description or []],
                linhas=[
                    [v.hex() if isinstance(v, bytes) else v for v in linha]
                    for linha in linhas[:limite_linhas]
                ],
                truncado=len(linhas) > limite_linhas,
            )
