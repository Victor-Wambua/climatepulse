# NOT BUILT on the dev machine (no Docker available). Staging only.
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1
RUN pip install --no-cache-dir uv==0.13.6
WORKDIR /app
COPY pyproject.toml uv.lock alembic.ini ./
COPY migrations ./migrations
COPY src ./src
RUN uv sync --frozen --no-dev && useradd -r -u 10001 app && mkdir -p /data/uploads && chown -R app /data
USER app
ENV CP_ENV=staging CP_UPLOAD_DIR=/data/uploads PATH="/app/.venv/bin:$PATH"
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/healthz')"
CMD ["sh", "-c", "climatepulse init-db && uvicorn climatepulse.web.factory:app --host 0.0.0.0 --port 8000 --proxy-headers"]
