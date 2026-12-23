# Start PostgreSQL + Redis via Docker Compose and launch local FastAPI + Vite dev servers
Write-Host "Starting PostgreSQL (PostGIS) and Redis..."
docker compose up -d postgres redis

Write-Host "Running Alembic migrations..."
& "02-backend\.venv\Scripts\alembic.exe" -c "02-backend\alembic.ini" upgrade head

Write-Host "Starting FastAPI backend on http://localhost:8000 ..."
Start-Process powershell -ArgumentList "-NoExit", "-Command", "& '02-backend\.venv\Scripts\uvicorn.exe' app.main:app --app-dir 02-backend --host 0.0.0.0 --port 8000"

Write-Host "Starting Vite frontend on http://localhost:5173 ..."
Push-Location "01-frontend"
npm run dev -- --host 0.0.0.0 --port 5173
Pop-Location
