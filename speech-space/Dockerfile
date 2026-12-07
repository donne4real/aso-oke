# Aso Oke speech-to-text Space (Nov 18, 2026): Meta Omnilingual ASR on a small T4 GPU Space. Pins unchanged from the Nov 13 test.
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends libsndfile1 ffmpeg git build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user PATH=/home/user/.local/bin:$PATH PYTHONUNBUFFERED=1
WORKDIR /home/user/app

RUN pip install --no-cache-dir --upgrade pip

# 1. torch and torchaudio together, same version, CUDA 12.8 build (omnilingual-asr needs torch 2.8.0 exactly)
RUN pip install --no-cache-dir torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128

# 2. the speech model's own packages
RUN pip install --no-cache-dir omnilingual-asr jiwer soundfile

# 3. pyarrow (pulled in by fairseq2) needs numpy 2 or newer; then the web page library
RUN pip install --no-cache-dir -U "numpy>=2" "gradio==5.29.0"

COPY --chown=user . /home/user/app

EXPOSE 7860
CMD ["python", "app.py"]
