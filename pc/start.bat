@echo off
REM Chromecast Remote - first-time setup and start (Windows)
cd /d "%~dp0"
set "PY=py -3"
where py >nul 2>nul
if errorlevel 1 set "PY=python"
if "%PY%"=="python" (
  where python >nul 2>nul
  if errorlevel 1 (
    echo Python was not found. Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
    pause
    exit /b 1
  )
)
if not exist .venv (
  echo Setting up for the first time, this takes a minute...
  %PY% -m venv .venv || goto :fail
  .venv\Scripts\python -m pip install --upgrade pip >nul
  .venv\Scripts\python -m pip install -r requirements.txt || goto :fail
)
.venv\Scripts\python app.py %*
pause
exit /b 0
:fail
echo Setup failed. See the messages above.
pause
exit /b 1
