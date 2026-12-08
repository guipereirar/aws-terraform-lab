FROM python:3.12-alpine

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_HOST=0.0.0.0 \
    APP_PORT=8000 \
    APP_NAME=aws-cloud-observability-app \
    APP_VERSION=1.0.0

WORKDIR /app

RUN addgroup -S appgroup && adduser -S appuser -G appgroup

COPY main.py /app/main.py

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD python -c "import http.client, sys; c=http.client.HTTPConnection('127.0.0.1', 8000, timeout=3); c.request('GET', '/health'); sys.exit(0 if c.getresponse().status == 200 else 1)"

CMD ["python", "main.py"]
