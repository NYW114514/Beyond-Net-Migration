@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto existing
where py >nul 2>&1
if not errorlevel 1 goto pylauncher
where python >nul 2>&1
if not errorlevel 1 goto pythonpath
echo Python was not found. Install Python 3.10 or newer, then run this file again.
echo See README.md for manual setup.
goto finished
:existing
".venv\Scripts\python.exe" bootstrap_dashboard.py %*
goto finished
:pylauncher
py -3 bootstrap_dashboard.py %*
goto finished
:pythonpath
python bootstrap_dashboard.py %*
:finished
pause
