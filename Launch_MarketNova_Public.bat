@echo off
title MarketNova AI - Public Deployment
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0Launch_MarketNova_Public.ps1"
pause
