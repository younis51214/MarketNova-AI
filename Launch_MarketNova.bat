@echo off
title MarketNova AI - Intelligence Beyond Data
cd /d E:\MarketMindAI

curl.exe --silent --fail --max-time 3 http://127.0.0.1:8501/health >nul

if errorlevel 1 (
    start "MarketNova AI Server" venv\Scripts\python.exe -m waitress --listen=127.0.0.1:8501 app:app
    timeout /t 10 /nobreak >nul
)

curl.exe --silent --fail --max-time 5 http://127.0.0.1:8501/health >nul

if errorlevel 1 (
    echo Server startup failed.
    pause
    exit /b 1
)

start "" http://127.0.0.1:8501
exit
