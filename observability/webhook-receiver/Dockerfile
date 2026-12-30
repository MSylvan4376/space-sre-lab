FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN groupadd --system --gid 10001 receiver \
    && useradd --system --uid 10001 \
       --gid receiver --no-create-home receiver

COPY receiver.py /app/receiver.py

USER 10001:10001

EXPOSE 8081

HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=3 \
    CMD ["python", "-c", "import http.client; c = http.client.HTTPConnection('127.0.0.1', 8081, timeout=2); c.request('GET', '/healthz'); assert c.getresponse().status == 200; c.close()"]

CMD ["python", "receiver.py"]
