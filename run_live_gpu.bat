@echo off
setlocal
cd /d "%~dp0"
if not exist "%~dp0benchmarks" mkdir "%~dp0benchmarks"
echo === KAIROS v3.0.0 - Live GPU/Screen (auto) ===
"%~dp0bin\kairos.exe" live --mode auto --source screen --seconds 15 --out "%~dp0benchmarks\live_v3_auto.json"
echo.
echo (Exit code: %ERRORLEVEL%)
pause
