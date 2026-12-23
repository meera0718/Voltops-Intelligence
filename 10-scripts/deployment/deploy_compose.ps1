# Validate and build full Docker Compose stack (Postgres, Redis, Backend, Frontend)
docker compose config --quiet
if ($LASTEXITCODE -ne 0) { throw "docker-compose.yml validation failed" }
docker compose up -d --build
docker compose ps
