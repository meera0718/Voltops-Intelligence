# Local Development, Ingestion, Training & Testing Guide

## 1. Start Database & Redis

```powershell
docker compose up -d postgres redis
```

## 2. Apply Migrations & Ingest Public Datasets

```powershell
& "02-backend\.venv\Scripts\python.exe" "10-scripts\database\migrate.py"
& "02-backend\.venv\Scripts\python.exe" "10-scripts\run_all_ingestion.py"
& "02-backend\.venv\Scripts\python.exe" "10-scripts\verify_database.py"
```

## 3. Train & Register ML Models

```powershell
& "02-backend\.venv\Scripts\python.exe" "10-scripts\ml\train_all_models.py"
```

## 4. Run Backend API & React Frontend

```powershell
& "02-backend\.venv\Scripts\uvicorn.exe" app.main:app --app-dir 02-backend --host 0.0.0.0 --port 8000
Push-Location "01-frontend"; npm run dev -- --port 5173 --strictPort
```

## 5. Run Complete Test Suite

```powershell
& "02-backend\.venv\Scripts\python.exe" "10-scripts\testing\run_all_tests.py"
```
