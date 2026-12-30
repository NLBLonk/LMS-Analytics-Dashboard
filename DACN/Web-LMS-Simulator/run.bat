@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe call setup.bat
set LMS_OPEN_BROWSER=1
.venv\Scripts\python.exe app.py
if errorlevel 1 pause
