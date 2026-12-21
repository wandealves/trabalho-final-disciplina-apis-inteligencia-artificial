"""Cria o banco de demonstração. Uso: python -m app.agent.seed [--recriar]"""

import argparse
import os
import random
import sqlite3
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

from app.config import Settings

# Os comentários ficam gravados no esquema e chegam ao modelo junto com o DDL.
DDL = """
CREATE TABLE produtos (
    produto_id INTEGER PRIMARY KEY,
    nome TEXT NOT NULL, -- ex.: 'Notebook'
    preco REAL NOT NULL -- preço atual de tabela, em reais
);
CREATE TABLE filiais (
    filial_id INTEGER PRIMARY KEY,
    nome TEXT NOT NULL, -- 'Filial Centro', 'Filial Norte' ou 'Filial Sul'
    localizacao TEXT NOT NULL -- cidade, ex.: 'São Paulo'
);
CREATE TABLE clientes (
    cliente_id INTEGER PRIMARY KEY,
    nome TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    cidade TEXT NOT NULL,
    data_cadastro DATE NOT NULL -- formato 'YYYY-MM-DD'
);
CREATE TABLE pedidos (
    pedido_id INTEGER PRIMARY KEY,
    cliente_id INTEGER NOT NULL,
    filial_id INTEGER NOT NULL,
    data_pedido DATE NOT NULL, -- formato 'YYYY-MM-DD'
    status TEXT NOT NULL CHECK (status IN ('pendente', 'pago', 'entregue', 'cancelado')),
    FOREIGN KEY (cliente_id) REFERENCES clientes (cliente_id),
    FOREIGN KEY (filial_id) REFERENCES filiais (filial_id)
);
CREATE TABLE itens_pedido (
    item_id INTEGER PRIMARY KEY,
    pedido_id INTEGER NOT NULL,
    produto_id INTEGER NOT NULL,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    preco_unitario REAL NOT NULL, -- preço cobrado; valor do item = quantidade * preco_unitario
    FOREIGN KEY (pedido_id) REFERENCES pedidos (pedido_id),
    FOREIGN KEY (produto_id) REFERENCES produtos (produto_id)
);
CREATE INDEX idx_pedidos_data ON pedidos (data_pedido);
CREATE INDEX idx_pedidos_cliente ON pedidos (cliente_id);
CREATE INDEX idx_itens_pedido ON itens_pedido (pedido_id);
"""

# Produtos e filiais vêm do notebook da base de conhecimento.
PRODUTOS = [
    (1, "Notebook", 3500.0),
    (2, "Smartphone", 2000.0),
    (3, "Tablet", 1500.0),
    (4, "Monitor", 800.0),
    (5, "Teclado", 150.0),
]
FILIAIS = [
    (1, "Filial Centro", "São Paulo"),
    (2, "Filial Norte", "Rio de Janeiro"),
    (3, "Filial Sul", "Porto Alegre"),
]
CLIENTES = [
    "Ana Souza", "Bruno Lima", "Carla Mendes", "Diego Rocha", "Elisa Prado", "Fábio Nunes",
    "Gabriela Reis", "Hugo Castro", "Isabela Duarte", "João Freitas", "Karina Lopes",
    "Lucas Teixeira", "Marina Alves", "Nelson Barros", "Olívia Campos", "Paulo Vieira",
    "Queila Ramos", "Rafael Moura", "Sofia Martins", "Tiago Pires", "Úrsula Farias",
    "Vitor Cardoso", "Wagner Melo", "Xênia Borges", "Yara Gomes", "Zeca Monteiro",
    "Beatriz Cunha", "Caio Ribeiro", "Daniela Torres", "Eduardo Pinto",
]
TOTAL_PEDIDOS = 600
DIAS_HISTORICO = 365


def criar_banco(caminho: Path, recriar: bool = False, hoje: date | None = None) -> bool:
    """Cria o banco se faltar (ou se `recriar`). Devolve True quando criou."""
    if caminho.exists() and not recriar:
        return False
    hoje = hoje or date.today()
    sorteio = random.Random(42)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    # Monta em arquivo temporário para nunca deixar um banco pela metade.
    temporario = caminho.with_name(f"{caminho.name}.tmp")
    temporario.unlink(missing_ok=True)

    clientes = [
        (
            i, nome, f"cliente{i}@example.com", sorteio.choice(FILIAIS)[2],
            (hoje - timedelta(days=sorteio.randint(DIAS_HISTORICO, 900))).isoformat(),
        )
        for i, nome in enumerate(CLIENTES, 1)
    ]
    pesos = [sorteio.uniform(0.3, 3) for _ in CLIENTES]
    datas = sorted(hoje - timedelta(days=sorteio.randrange(DIAS_HISTORICO)) for _ in range(TOTAL_PEDIDOS))
    pedidos, itens = [], []
    for pedido_id, data in enumerate(datas, 1):
        pedidos.append((
            pedido_id,
            sorteio.choices(range(1, len(CLIENTES) + 1), pesos)[0],
            sorteio.choice(FILIAIS)[0],
            data.isoformat(),
            sorteio.choices(["pendente", "pago", "entregue", "cancelado"], [1, 3, 5, 1])[0],
        ))
        for produto_id, _, preco in sorteio.sample(PRODUTOS, sorteio.randint(1, 3)):
            itens.append((len(itens) + 1, pedido_id, produto_id, sorteio.randint(1, 10), preco))

    with closing(sqlite3.connect(temporario)) as conn, conn:
        conn.executescript(DDL)
        for tabela, linhas in (
            ("produtos", PRODUTOS), ("filiais", FILIAIS), ("clientes", clientes),
            ("pedidos", pedidos), ("itens_pedido", itens),
        ):
            marcadores = ", ".join("?" * len(linhas[0]))
            conn.executemany(f"INSERT INTO {tabela} VALUES ({marcadores})", linhas)
    os.replace(temporario, caminho)
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Cria o banco de demonstração do FalaSQL.")
    parser.add_argument("--recriar", action="store_true", help="apaga e recria o banco com datas atuais")
    destino = Settings().database_path
    criou = criar_banco(destino, recriar=parser.parse_args().recriar)
    print(f"Banco criado em {destino}" if criou else f"Banco já existe em {destino} (use --recriar)")
