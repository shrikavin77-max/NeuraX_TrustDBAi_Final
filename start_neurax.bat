@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Missing Python environment. Run setup_neurax.bat first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" backend\launch.py %*
if errorlevel 1 (
  echo Startup failed. Check Python, setup and whether port 8000 is free.
  if "%~1"=="" pause
  exit /b 1
)
