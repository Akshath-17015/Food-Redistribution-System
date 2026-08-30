@echo off
echo Seeding database...
.\.venv\Scripts\python.exe -m backend.seed_db

echo Starting FastAPI Backend on http://127.0.0.1:8000...
start "FastAPI Backend" cmd /k ".\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000"

echo Starting Vite Frontend on http://localhost:5173...
start "Vite Frontend" cmd /k "cd frontend && npm run dev"

echo All services launched!
