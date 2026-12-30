@echo off
title NEXORA GLOBAL - AI Education, Trade & Software Platform
cd /d "%~dp0"
echo Starting NEXORA GLOBAL SaaS & Marketplace Server on http://localhost:8000 ...
start "" "http://localhost:8000"
".venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
pause
