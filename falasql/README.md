# FalaSQL

**Text-to-SQL**. Você pergunta em português; o agente gera a consulta SQL, valida, executa no banco e explica o resultado.

O projeto utiliza linguagem natural para acionar agentes de IA que interpretam a solicitação, elaboram a consulta SQL, validam sua segurança e correção e, após a aprovação, executam a consulta no banco de dados. Em seguida, os agentes processam os resultados e retornam as informações ao usuário em linguagem natural.

A aplicação utiliza um banco de dados SQLite com as seguintes tabelas:

- `produtos`
- `filiais`
- `clientes`
- `pedidos`
- `itens_pedido`

## Como executar

Requer [uv](https://docs.astral.sh/uv/). Dentro da pasta `falasql/`:

```bash
uv sync
cp .env.example .env     # escolha o provedor e preencha a chave
uv run uvicorn app.main:app --reload
```

O banco de demonstração é criado na primeira inicialização. A documentação interativa fica em <http://localhost:8000/docs>.

| Provedor | Configuração no `.env` |
|---|---|
| Groq (padrão) | `LLM_PROVIDER=groq` e `GROQ_API_KEY=...` |
| Ollama (local) | `LLM_PROVIDER=ollama`, depois de `ollama pull qwen2.5-coder:7b` |

> Com Groq, a pergunta, o esquema e as linhas do resultado são enviados à Groq. Com Ollama, nada sai da máquina.

## Com Docker

Com o `.env` preenchido:

```bash
docker compose up -d --build
```

A API fica em <http://localhost:8001/docs>, acessível só desta máquina. Para usar outra porta: `FALASQL_PORTA=9000 docker compose up -d`.

| Ação | Comando |
|---|---|
| Ver os logs | `docker compose logs -f` |
| Recriar o banco com datas atuais | `docker compose exec falasql python -m app.agent.seed --recriar` |
| Parar, mantendo o banco | `docker compose down` |
| Parar e apagar o banco | `docker compose down -v` |

O banco fica no volume `dados`, separado do `falasql.db` local.

**Ollama com Docker:** o contêiner acessa o Ollama da máquina por `host.docker.internal`. No Linux, o Ollama só aceita conexões locais por padrão; para o contêiner alcançá-lo, inicie-o com `OLLAMA_HOST=0.0.0.0`. Isso também o expõe à rede, então proteja a porta 11434 com firewall.

## Uso

Os exemplos usam a porta 8000; com Docker, troque por 8001.


```bash
curl -X POST http://localhost:8000/api/v1/consultas \
  -H "Content-Type: application/json" \
  -d '{"pergunta": "Quais são os 10 clientes com maior volume de pedidos neste mês?"}'
```

A resposta traz a interpretação, o `sql`, as `colunas` e `linhas`, a `resposta` em português e os `avisos`.

| Rota | Função |
|---|---|
| `POST /api/v1/consultas` | Responde a uma pergunta |
| `GET /api/v1/esquema` | Tabelas, colunas e relacionamentos |
| `GET /health` | Estado do serviço e do banco |

| Status | Significado |
|---|---|
| 422 | Entrada inválida, pergunta não respondível, pedido de alteração ou SQL válido não obtido |
| 502 | Falha no modelo de linguagem |
| 503 | Chave da Groq ausente ou banco indisponível |
| 504 | Tempo excedido no modelo ou no banco |

## Fluxo do agente

```mermaid
flowchart TD
    A[consultar_esquema] --> B[interpretar_pergunta]
    B -->|não respondível ou pede alteração| X[Erro 422]
    B --> C[gerar_sql]
    C --> D[validar_sql]
    D -->|aprovado| E[executar_sql]
    D -->|reprovado| R[revisar_sql]
    E -->|erro do banco| R
    R --> C
    E --> F[interpretar_resultado]
```

O ciclo de correção se repete até `MAX_REVISOES` (padrão 2). Depois disso, SQL inválido ou inseguro não é executado e a API devolve 422. Se o SQL é seguro e só o QA discordou, ele é executado com `aprovada: false` e um aviso.

## Segurança

- O validador aceita uma única instrução `SELECT`, só sobre tabelas conhecidas.
- O SQLite abre em modo somente leitura e recusa qualquer outra operação, mesmo se o validador falhar.
- Há limite de linhas (`MAX_LINHAS`) e de tempo (`SQL_TIMEOUT_SEGUNDOS`).
- Não há autenticação: não exponha o serviço publicamente sem adicioná-la.

O validador garante que a consulta é segura, não que ela é correta. Confira o `sql` devolvido antes de usar o resultado em decisões.

## Banco de demonstração

`clientes`, `produtos`, `filiais`, `pedidos` e `itens_pedido`: 30 clientes e 600 pedidos fictícios nos 12 meses anteriores à criação. Para trazer as datas até hoje:

```bash
uv run python -m app.agent.seed --recriar
```

## Testes

```bash
uv run pytest
```

Usam um modelo falso: não precisam de rede nem de chave.
