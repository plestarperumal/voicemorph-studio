@echo off
title VoiceMorph Studio Launcher
echo Starting VoiceMorph Studio (Backend + Frontend)...
start "VoiceMorph Backend (8000)" cmd /k "cd /d f:\perumal\voice\backend && .\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000"
start "VoiceMorph Frontend (5173)" cmd /k "cd /d f:\perumal\voice\frontend && npm run dev"
timeout /t 3 /nobreak >nul
start http://127.0.0.1:5173/
echo VoiceMorph Studio launched! Keep the two terminal windows open while using the app.
