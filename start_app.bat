@echo off
title VoiceMorph Studio Launcher (Local + Public HTTPS)
echo Starting VoiceMorph Studio...
start "VoiceMorph Backend (8000)" cmd /k "cd /d f:\perumal\voice\backend && .\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000"
start "VoiceMorph Frontend (5173)" cmd /k "cd /d f:\perumal\voice\frontend && npm run dev"
start "VoiceMorph Public HTTPS Tunnel" cmd /k "cd /d f:\perumal\voice && .\cloudflared.exe tunnel --url http://127.0.0.1:8000"
timeout /t 4 /nobreak >nul
start http://127.0.0.1:8000/
echo.
echo Local URL : http://127.0.0.1:8000/
echo Public URL: Check the "VoiceMorph Public HTTPS Tunnel" window for your https://*.trycloudflare.com link!
