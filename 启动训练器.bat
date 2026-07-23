@echo off
setlocal
cd /d "%~dp0"

set "CONDA_BASE="
where conda >nul 2>&1
if not errorlevel 1 for /f "delims=" %%I in ('conda info --base 2^>nul') do set "CONDA_BASE=%%I"

if defined CONDA_BASE if exist "%CONDA_BASE%\python.exe" (
    "%CONDA_BASE%\python.exe" main.py
    if errorlevel 1 goto failed
    exit /b 0
)

python main.py
if errorlevel 1 goto failed
exit /b 0

:failed
pause
exit /b 1
