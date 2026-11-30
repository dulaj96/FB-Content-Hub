@echo off
echo ========================================================
echo Starting FB Content Hub (FastAPI Backend + React Frontend)
echo ========================================================

start "FB Content Hub - Backend (Port 8000)" cmd /k "cd /d E:\fb-content-hub\backend && uvicorn main:app --host 0.0.0.0 --port 8000 --reload"

start "FB Content Hub - Frontend (Port 5173)" cmd /k "cd /d E:\fb-content-hub\frontend && npm run dev"

echo.
echo Both servers are launching!
echo Backend API: http://localhost:8000/docs
echo Frontend App: http://localhost:5173
echo ========================================================
pause
