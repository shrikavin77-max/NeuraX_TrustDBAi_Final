@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if exist ".venv\Scripts\python.exe" goto install
py -3.11 -V >nul 2>&1
if not errorlevel 1 (
  py -3.11 -m venv .venv || exit /b 1
  goto install
)
python -c "import sys; sys.exit(sys.version_info[:2] != (3, 11))" >nul 2>&1
if errorlevel 1 (
  echo Install Python 3.11 with the Windows launcher or add Python 3.11 to PATH.
  exit /b 1
)
python -m venv .venv || exit /b 1

:install
".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt || exit /b 1
call start_neurax.bat --check || exit /b 1
echo Setup complete. Run start_neurax.bat to open NEURA-X.
exit /b 0
