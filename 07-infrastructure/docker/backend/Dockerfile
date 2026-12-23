FROM python:3.13-slim

WORKDIR /workspace

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

COPY 02-backend/requirements.txt /workspace/02-backend/requirements.txt
RUN pip install --no-cache-dir -r /workspace/02-backend/requirements.txt

COPY 02-backend /workspace/02-backend
COPY 03-optimization-engine /workspace/03-optimization-engine
COPY 04-simulation-engine /workspace/04-simulation-engine
COPY 06-ml-engine/src /workspace/06-ml-engine/src
COPY 06-ml-engine/artifacts /workspace/06-ml-engine/artifacts
COPY 05-database/migrations /workspace/05-database/migrations

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
  CMD curl -fsS http://localhost:8000/api/v1/health || exit 1

CMD ["sh", "-c", "alembic -c 02-backend/alembic.ini upgrade head && uvicorn app.main:app --app-dir 02-backend --host 0.0.0.0 --port 8000"]
