# finlab

API de busca e perguntas (RAG) sobre relatórios financeiros da SEC, com Qdrant local e Groq.

## Como executar

Requer [uv](https://docs.astral.sh/uv/) e Docker. Rode tudo dentro da pasta `finlab/`:

```bash
cp api/.env.example .env                                # preencha GROQ_API_KEY e EDGAR_EMAIL
docker compose up -d                                    # Qdrant em http://localhost:6333
uv sync --group ingestion
uv run python ingestion/create_collection.py            # só na primeira vez
uv run python ingestion/ingestion.py AAPL MSFT          # baixa e indexa os relatórios
uv run uvicorn main:app --app-dir api --port 8000
```

A documentação da API fica em <http://localhost:8000/docs> e o painel do Qdrant em <http://localhost:6333/dashboard>.

Os dados ficam no volume `qdrant_dados`. `docker compose down` os mantém; `docker compose down -v` os apaga.

## Empresas

`ingestion.py` aceita um ou mais tickers de empresas que entregam relatórios 10-K e 10-Q à SEC. Empresas estrangeiras que usam outros formulários, como o 20-F, não são suportadas. Rodar de novo substitui os relatórios já indexados da empresa, sem afetar as outras.

## Documentos próprios

Coloque os arquivos `.pdf`, `.md` ou `.txt` em uma pasta com o ticker da empresa, ou direto em `documentos/` com o ticker como nome do arquivo:

```
ingestion/documentos/
├── MSFT.md
└── PETR4/
    └── relatorio-2025.pdf
```

```bash
uv run python ingestion/ingestion_arquivos.py PETR4     # uma ou mais empresas
uv run python ingestion/ingestion_arquivos.py           # todas as empresas
```

Rodar de novo deixa os documentos indexados da empresa iguais aos da pasta, sem afetar os relatórios da SEC. Para atualizar, troque os arquivos e rode outra vez. PDFs digitalizados (só imagem) são ignorados, com aviso.

Os modelos de embedding foram treinados principalmente em inglês; em documentos em português, a busca tende a ser menos precisa.

## Filtro por empresa

Em `/search` e `/rag`, o campo opcional `ticker` restringe a busca a uma empresa:

```bash
curl -X POST http://localhost:8000/rag \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the main risks?", "ticker": "MSFT"}'
```
