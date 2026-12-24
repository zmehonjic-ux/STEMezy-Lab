@echo off
rem Start a class trial with a double click. The first start needs the internet, later ones do not.
cd /d "%~dp0"
if not exist trial.py (
  echo Extract the whole folder from the ZIP file first. Then start this file again.
  pause
  exit /b 1
)
set PY=.venv\Scripts\python.exe
if not exist %PY% (
  echo Preparing STEMezy. This happens once and can take a few minutes.
  py -3 -m venv .venv >nul 2>&1 || python -m venv .venv >nul 2>&1
)
if not exist %PY% (
  echo Python is missing. Install it from https://www.python.org/downloads/release/python-31210/ and start this file again.
  pause
  exit /b 1
)
copy /b requirements.txt+requirements-trial.txt .venv\wanted.txt >nul
fc /b .venv\wanted.txt .venv\installed.txt >nul 2>&1
if errorlevel 1 (
  %PY% -m pip install --quiet --disable-pip-version-check -r requirements-trial.txt
  if errorlevel 1 (
    echo The installation did not finish. Check the internet connection and start this file again.
    pause
    exit /b 1
  )
  copy /y .venv\wanted.txt .venv\installed.txt >nul
)
%PY% trial.py %*
if errorlevel 1 pause
