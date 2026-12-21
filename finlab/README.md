# finlab

API de busca e perguntas (RAG) sobre relatórios financeiros da SEC, com Qdrant local e Groq.

## Como executar

Requer [uv](https://docs.astral.sh/uv/) e Docker. Rode tudo dentro da pasta `finlab/`:

```bash
cp api/.env.example .env                                # preencha GROQ_API_KEY e EDGAR_EMAIL
docker compose up -d                                    # Qdrant em http://localhost:6333
uv sync --group ingestion
uv run python ingestion/create_collection.py            # só na primeira vez
uv run python ingestion/ingestion.py                    # baixa e indexa os relatórios da Apple
uv run uvicorn main:app --app-dir api --port 8000
```

A documentação da API fica em <http://localhost:8000/docs> e o painel do Qdrant em <http://localhost:6333/dashboard>.

Os dados ficam no volume `qdrant_dados`. `docker compose down` os mantém; `docker compose down -v` os apaga. Rodar `ingestion.py` de novo duplica os trechos já indexados.
