FROM python:3.12-slim AS dependencias
COPY --from=ghcr.io/astral-sh/uv:0.9.0 /uv /bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

FROM python:3.12-slim
# "Hoje" e "este mês" dependem do fuso; sem isso o contêiner usaria UTC.
ENV TZ=America/Sao_Paulo \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" \
    DATABASE_PATH=/data/falasql.db
RUN useradd --uid 1000 --create-home falasql && install -d -o falasql -g falasql /data
WORKDIR /app
COPY --from=dependencias /app/.venv .venv
COPY app app
USER falasql
VOLUME /data
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=4)"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
