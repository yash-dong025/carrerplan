FROM python:3.12.10-slim-bookworm AS runtime

# uv version is pinned. Dependency versions come from uv.lock.
COPY --from=ghcr.io/astral-sh/uv:0.12.10 /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:${PATH}"

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src
COPY dashboard ./dashboard
COPY fixtures ./fixtures
RUN uv sync --frozen --no-dev \
    && useradd --create-home --uid 10001 --shell /usr/sbin/nologin careerpilot \
    && mkdir -p /var/lib/careerpilot \
    && chown -R careerpilot:careerpilot /app /var/lib/careerpilot

USER 10001:10001
EXPOSE 8000 8501

CMD ["uvicorn", "careerpilot.api:app", "--host", "0.0.0.0", "--port", "8000"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; response = urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3); raise SystemExit(0 if response.status == 200 else 1)"

