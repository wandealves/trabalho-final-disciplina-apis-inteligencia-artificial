FROM python:3.12-slim AS dependencias
COPY --from=ghcr.io/astral-sh/uv:0.9.0 /uv /bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock ./
# Só o necessário para a API e para os arquivos próprios; a ingestão da SEC exige o PyTorch.
RUN uv sync --locked --no-dev --no-install-project --group arquivos

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" \
    FASTEMBED_CACHE_PATH=/modelos
RUN useradd --uid 1000 --create-home finlab && install -d -o finlab -g finlab /modelos
WORKDIR /app
COPY --from=dependencias /app/.venv .venv
COPY api api
COPY ingestion ingestion
USER finlab
VOLUME /modelos
EXPOSE 8000
# A primeira inicialização baixa os modelos de embedding, por isso o start-period longo.
HEALTHCHECK --interval=30s --timeout=5s --start-period=15m --start-interval=5s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=4)"]
CMD ["sh", "-c", "python ingestion/create_collection.py && exec uvicorn main:app --app-dir api --host 0.0.0.0 --port 8000"]
