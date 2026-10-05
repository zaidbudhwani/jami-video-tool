# Always-on hosting: build once, run on any small cloud server (Fly.io, Railway, a VPS...).
# NOT YET BUILT OR RUN anywhere (no Docker on the development computer): build it once and run check_setup.py inside it.
# Needs ~4 GB RAM and 2+ CPUs for Whisper. Mount a disk at /data: videos, accounts and settings live there.
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg curl libgl1 libglib2.0-0 libgomp1 fonts-liberation fontconfig \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt requirements-nodeps.txt ./
RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir --no-deps -r requirements-nodeps.txt
# Background-noise remover (Linux build of the same program the Windows copy uses)
RUN mkdir -p assets/tools && curl -fsSL -o assets/tools/deep-filter \
    https://github.com/Rikorose/DeepFilterNet/releases/download/v0.5.6/deep-filter-0.5.6-x86_64-unknown-linux-musl \
    && chmod +x assets/tools/deep-filter
# Face-detection model for talking videos (not in git: too big for it, and fetched here instead)
RUN mkdir -p assets/models && curl -fsSL -o assets/models/blaze_face_short_range.tflite \
    https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/latest/blaze_face_short_range.tflite
# Speech-to-text model baked into the image so the first video doesn't sit "stuck" downloading 500 MB
ENV HF_HOME=/opt/hf
RUN python -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8')"
COPY . .

ENV JAMI_DATA_DIR=/data JAMI_HOSTED=1 PORT=8000
EXPOSE 8000
HEALTHCHECK CMD curl -fs http://localhost:8000/healthz || exit 1
# Set ADMIN_USER + ADMIN_PASSWORD (first account), ANTHROPIC_API_KEY and optionally APP_PASSWORD (creates "jami")
CMD ["sh", "-c", "uvicorn web.app:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
