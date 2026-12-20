FROM python:3.15-alpine

WORKDIR /app

COPY requirements.txt .
RUN apk add --no-cache gcc musl-dev && \
    pip install --no-cache-dir -r requirements.txt && \
    apk del gcc musl-dev

COPY src/ ./src/

ENV BONJOUR_LA_FUITE_WEBHOOK_URL=https://discord.com/api/webhooks/... \
    CERT_FR_WEBHOOK_URL=https://discord.com/api/webhooks/... \
    POLL_INTERVAL=3600

CMD ["python", "-m", "src.main"]
