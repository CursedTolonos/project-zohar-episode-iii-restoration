@echo off
setlocal
cd /d "%~dp0"
echo Episode III - Japanese Restoration by CursedTolonos
echo This installs NumPy locally with pip on first use, then opens the builder window.
if exist ".venv\Scripts\python.exe" goto deps
where py >nul 2>nul
if errorlevel 1 goto fallback
py -3.14 -m venv .venv
if errorlevel 1 goto fallback
goto deps
:fallback
python -m venv .venv
if errorlevel 1 goto fail
:deps
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check --only-binary=:all: -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -B gui.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Build failed. See the message above and README.md.
pause
exit /b 1
