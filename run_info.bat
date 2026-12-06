@echo off
setlocal
cd /d "%~dp0"
echo === KAIROS v3.0.0 - Info (Authorship + CASO/GPU probe) ===
"%~dp0bin\kairos.exe" info
echo.
echo (Exit code: %ERRORLEVEL%)
pause
