FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    curl \
    && curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

ENV HOME=/tmp \
    PORT=10000

WORKDIR /app

# Build frontend
COPY frontend/package*.json ./frontend/
RUN cd frontend && npm ci
COPY frontend ./frontend
RUN cd frontend && npm run build

# Install lightweight backend dependencies (fits cleanly in Render 512 MB free tier)
COPY backend/requirements-cloud.txt ./backend/
RUN pip install --no-cache-dir -r backend/requirements-cloud.txt

COPY backend ./backend
RUN mkdir -p /app/backend/storage/jobs /app/backend/storage/previews /app/backend/storage/local_voices \
    && chmod -R 777 /app/backend/storage

WORKDIR /app/backend
EXPOSE 10000

CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-10000}"]
