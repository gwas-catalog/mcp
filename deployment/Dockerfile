FROM python:3.13-slim-bullseye

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

WORKDIR /app

# Copy dependency manifests first for layer caching
COPY pyproject.toml uv.lock ./

# Install dependencies without the project itself (avoids re-running on source changes)
RUN uv sync --frozen --no-dev --no-install-project

# Copy source and install the project
COPY README.md ./
COPY src/ ./src/
RUN uv sync --frozen --no-dev --no-editable

RUN groupadd --gid 10002 gwas-mcp \
    && useradd --uid 10001 --gid gwas-mcp --no-create-home \
        --home-dir /nonexistent --shell /usr/sbin/nologin --no-log-init gwas-mcp

EXPOSE 8000
EXPOSE 9464

USER 10001:10002
ENTRYPOINT ["/app/.venv/bin/gwas-mcp"]
CMD ["--transport", "http"]
