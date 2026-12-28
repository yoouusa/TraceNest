@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
where py >nul 2>&1
if errorlevel 1 (
  python run.py stop
) else (
  py -3 run.py stop
)
if errorlevel 1 (
  pause
  exit /b 1
)
pause
