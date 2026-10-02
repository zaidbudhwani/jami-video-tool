# Always-on hosting: build once, run on any small cloud server (Fly.io, Railway, a VPS...).
# Needs ~4 GB RAM and 2+ CPUs for Whisper. Mount a disk at /data: videos, accounts and settings live there.
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg curl libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt requirements-nodeps.txt ./
RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir --no-deps -r requirements-nodeps.txt
# Background-noise remover (Linux build of the same program the Windows copy uses)
RUN mkdir -p assets/tools && curl -fsSL -o assets/tools/deep-filter \
    https://github.com/Rikorose/DeepFilterNet/releases/download/v0.5.6/deep-filter-0.5.6-x86_64-unknown-linux-musl \
    && chmod +x assets/tools/deep-filter
COPY . .

ENV JAMI_DATA_DIR=/data JAMI_HOSTED=1 HF_HOME=/data/hf PORT=8000
EXPOSE 8000
HEALTHCHECK CMD curl -fs http://localhost:8000/healthz || exit 1
# Set ADMIN_USER + ADMIN_PASSWORD (first account), ANTHROPIC_API_KEY and optionally APP_PASSWORD (creates "jami")
CMD ["sh", "-c", "uvicorn web.app:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
