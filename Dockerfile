# Production Dockerfile for AISHAI (Advanced Intelligent System for Hybrid Artificial Intelligence)
# Build: docker build -t aishai-service .
# Run:   docker run -p 8000:8000 -e RAG_OLLAMA_BASE_URL=http://host.docker.internal:11434 aishai-service

FROM python:3.11-slim

# Non-root user for security
RUN groupadd --gid 1000 app && useradd --uid 1000 --gid app --shell /bin/bash --create-home app

WORKDIR /app

# Install dependencies first (better layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Application code
COPY app/ ./app/
COPY run.py .

# Persistence dirs (optional mount in run)
RUN mkdir -p data/chroma_db data/feedback data/memory data/conversations && chown -R app:app data

USER app

EXPOSE 8000

# Environment defaults (override at run)
ENV RAG_HOST=0.0.0.0
ENV RAG_PORT=8000
ENV PYTHONUNBUFFERED=1

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
