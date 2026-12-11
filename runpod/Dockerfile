# RunPod Serverless worker: GPU-s Blender render (EEVEE/Cycles GPU).
# Build: docker build -t <dockerhub-user>/svauto-render -f runpod/Dockerfile .
FROM nvidia/cuda:12.4.1-runtime-ubuntu22.04
RUN apt-get update && apt-get install -y python3.11 python3-pip ffmpeg libegl1 libgl1 libxi6 libxkbcommon0 libsm6 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip3 install -r requirements.txt runpod bpy
COPY pipeline ./pipeline
COPY config ./config
COPY runpod/handler.py .
ENV USE_GPU=1
CMD ["python3", "-u", "handler.py"]
