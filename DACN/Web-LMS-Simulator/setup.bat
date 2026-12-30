@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (pause & exit /b 1)
if not exist .env copy /-Y .env.example .env
echo San sang. Mo run.bat de khoi dong.
pause
