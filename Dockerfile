FROM ghcr.io/astral-sh/uv:python3.15-alpine

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

COPY pyproject.toml uv.lock ./
RUN apk add --no-cache gcc musl-dev && \
    uv sync --frozen --no-dev && \
    uv cache clean && \
    apk del gcc musl-dev

COPY src/ ./src/

ENV BONJOUR_LA_FUITE_WEBHOOK_URL=https://discord.com/api/webhooks/... \
    CERT_FR_WEBHOOK_URL=https://discord.com/api/webhooks/... \
    POLL_INTERVAL=3600

ENV PATH="/app/.venv/bin:$PATH"

CMD ["python", "-m", "src.main"]
