# Multi-arch friendly (amd64 + arm64) for a Raspberry Pi or any Docker host.
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATA_DIR=/data \
    DISK_ROOT=/disk \
    PORT=8050 \
    TZ=America/New_York \
    APP_TZ=America/New_York

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl tzdata ffmpeg samba samba-vfs-modules \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY share/render.sh /opt/cloud-disk/render.sh

RUN mkdir -p /data /disk /opt/cloud-disk \
    && useradd --create-home --uid 10001 appuser \
    && chown -R appuser:appuser /app /data /disk \
    && chmod 755 /opt/cloud-disk/render.sh

VOLUME ["/data", "/disk"]
EXPOSE 8050 445

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
  CMD curl -fsS "http://127.0.0.1:${PORT}/api/health" || exit 1

CMD ["python", "-m", "app.serve"]
