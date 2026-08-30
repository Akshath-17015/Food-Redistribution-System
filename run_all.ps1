# Reset & Seed Database
Write-Host "Seeding database..." -ForegroundColor Green
& "$PSScriptRoot\.venv\Scripts\python.exe" -m backend.seed_db

# Start Backend Server in a new window
Write-Host "Starting FastAPI Backend Server on http://127.0.0.1:8000..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "& '$PSScriptRoot\.venv\Scripts\python.exe' -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000" -WorkingDirectory $PSScriptRoot

# Start Frontend Dev Server in a new window
Write-Host "Starting Vite Frontend Dev Server on http://localhost:5173..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "npm run dev" -WorkingDirectory "$PSScriptRoot\frontend"

Write-Host "Both backend and frontend servers are running!" -ForegroundColor Green
