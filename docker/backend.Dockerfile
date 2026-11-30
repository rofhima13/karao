# CUDA runtime base so Demucs/WhisperX get GPU acceleration (cuDNN included
# for faster-whisper/ctranslate2). The worker falls back to CPU when no GPU
# is exposed to the container.
FROM nvidia/cuda:12.4.1-cudnn-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive \
    PIP_NO_CACHE_DIR=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 python3-pip ffmpeg libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv/karao

COPY backend/requirements.txt ./
RUN pip3 install --no-cache-dir -r requirements.txt

COPY backend/app ./app

ENV KARAO_INPUT_DIR=/data/input \
    KARAO_OUTPUT_DIR=/data/output \
    KARAO_DB_PATH=/data/db/karao.db

EXPOSE 8000
# The API by default; the worker service overrides the command in compose.
CMD ["python3", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
