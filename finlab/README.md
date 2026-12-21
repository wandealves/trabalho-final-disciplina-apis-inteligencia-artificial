# FinLab

O FinLab é um serviço de RAG (Retrieval-Augmented Generation) para consultar, em linguagem natural, relatórios financeiros de empresas listadas em bolsa. Os documentos, que podem ser relatórios 10-K e 10-Q da SEC ou arquivos próprios em PDF, Markdown e texto, são divididos em trechos, convertidos em embeddings e armazenados em um banco vetorial Qdrant local. A cada pergunta, a API, construída com FastAPI, recupera os trechos mais relevantes por busca híbrida, com filtro opcional por ativo, e um LLM executado na Groq gera a resposta com base nesse conteúdo.

## Como executar

Rode tudo dentro da pasta `finlab/`. Antes de começar, crie o `.env` e preencha `GROQ_API_KEY` (e `EDGAR_EMAIL`, se for baixar relatórios da SEC):

```bash
cp api/.env.example .env
```

### Com Docker

```bash
docker compose up -d --build
docker compose logs -f ingestao    # acompanha a ingestão
```

| Serviço | Função |
|---|---|
| `qdrant` | Banco vetorial, em <http://localhost:6333/dashboard> |
| `api` | API, em <http://localhost:8000/docs>; cria a collection, se não existir |
| `ingestao` | Indexa todos os arquivos de `ingestion/documentos/` e termina |

A primeira subida é demorada: baixa os modelos de embedding (cerca de 500 MB) e indexa todos os documentos, o que pode levar vários minutos. A API já responde durante a ingestão, com as empresas indexadas até o momento.

A ingestão roda a cada `docker compose up`, mas só reprocessa as empresas cujos documentos mudaram. Para indexar um arquivo novo, coloque-o na pasta e rode `docker compose up -d` de novo.

Se a porta 8000 estiver ocupada, defina outra: `FINLAB_PORTA=8002 docker compose up -d`.

Os relatórios da SEC não são baixados no contêiner. Para incluí-los, rode `ingestion.py` na sua máquina, como abaixo; ele grava no mesmo Qdrant.

### Sem Docker para a API

Requer [uv](https://docs.astral.sh/uv/). Só o Qdrant roda em contêiner:

```bash
docker compose up -d qdrant                             # Qdrant em http://localhost:6333
uv sync --group ingestion
uv run python ingestion/create_collection.py            # cria a collection, se não existir
uv run python ingestion/ingestion.py AAPL MSFT          # baixa e indexa os relatórios da SEC
uv run python ingestion/ingestion_arquivos.py           # indexa os arquivos próprios
uv run uvicorn main:app --app-dir api --port 8000
```

Os dados ficam no volume `qdrant_dados`. `docker compose down` os mantém; `docker compose down -v` os apaga.

## Documentos

`ingestion.py` aceita um ou mais tickers de empresas que entregam relatórios 10-K e 10-Q à SEC. Empresas estrangeiras que usam outros formulários, como o 20-F, não são suportadas. Rodar de novo substitui os relatórios já indexados da empresa, sem afetar as outras.

Coloque os arquivos `.pdf`, `.md` ou `.txt` em uma pasta com o ticker da empresa, ou direto em `documentos/` com o ticker como nome do arquivo:

```
ingestion/documentos/
├── MSFT.md
└── PETR4/
    └── relatorio-2025.pdf
```

```bash
uv run python ingestion/ingestion_arquivos.py NVDA MSFT PETR4 # uma ou mais empresas, pode passar uma ou varias
uv run python ingestion/ingestion_arquivos.py           # todas as empresas
```

Rodar de novo deixa os documentos indexados da empresa iguais aos da pasta, sem afetar os relatórios da SEC. Para atualizar, troque os arquivos e rode outra vez. PDFs digitalizados (só imagem) são ignorados, com aviso.

Os modelos de embedding foram treinados principalmente em inglês; em documentos em português, a busca tende a ser menos precisa.

## APIs

As duas rotas fazem a mesma busca nos documentos. A diferença está no que devolvem: `/search` retorna os trechos encontrados, e `/rag` usa esses trechos para que um LLM da Groq escreva uma resposta.

### Entrada (igual nas duas)

Ambas são `POST` e recebem este JSON:

```json
{
  "query": "What are the main risks for Apple?",
  "limit": 3,
  "ticker": "AAPL"
}
```

| Campo | Obrigatório | Função |
|---|---|---|
| `query` | sim | Pergunta em linguagem natural |
| `limit` | não (padrão 3) | Quantidade máxima de trechos |
| `ticker` | não | Restringe a busca a uma empresa; sem ele, busca em todas |

### `/search`: encontra os trechos

1. Converte a pergunta em três representações: densa (significado), esparsa BM25 (palavras-chave) e ColBERT (comparação detalhada, termo a termo).
2. Busca no Qdrant até 20 trechos por significado e até 20 por palavras-chave.
3. Combina as duas listas com o método RRF e mantém os 15 melhores.
4. Reordena com o ColBERT e devolve os `limit` primeiros.

```json
{
  "results": [
    {
      "score": 1.0,
      "text": "The Company's business can be impacted by...",
      "metadata": { "ticker": "AAPL", "form_type": "10-K" }
    }
  ]
}
```

### `/rag`: responde à pergunta

1. Executa a mesma busca do `/search`.
2. Junta os trechos encontrados em um contexto.
3. Envia o contexto e a pergunta ao modelo `openai/gpt-oss-20b` na Groq, com temperatura 0 para reduzir a variação das respostas.
4. Devolve a resposta e os metadados dos trechos usados.

```json
{
  "query": "What are the main risks for Apple?",
  "answer": "The main risks include...",
  "metadata": [
    { "ticker": "AAPL", "form_type": "10-K", "score": 1.0 }
  ]
}
```

O `metadata` mostra de quais documentos a resposta saiu, mas não traz o texto dos trechos. Para ver o texto, use o `/search` com a mesma pergunta.

### Comparação

| | `/search` | `/rag` |
|---|---|---|
| Devolve | Trechos originais | Resposta redigida |
| Usa a Groq | Não | Sim |
| Envia dados para fora | Não | Sim, a pergunta e os trechos vão para a Groq |
| Sem resultados | `"results": []` | Mensagem fixa, sem chamar a Groq |
| Indicado para | Conferir fontes e avaliar a busca | Entregar a resposta ao usuário |

### Exemplo

Em `/search` e `/rag`, o campo opcional `ticker` restringe a busca a uma empresa:

```bash
curl -X POST http://localhost:8000/rag \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the main risks?", "ticker": "MSFT"}'
```
