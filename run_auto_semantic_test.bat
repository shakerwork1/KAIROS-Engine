@echo off
setlocal
cd /d "%~dp0"
if not exist "%~dp0benchmarks" mkdir "%~dp0benchmarks"
echo === KAIROS v3.0.0 - Semantic Flapping Stress Test (auto, synthetic) ===
"%~dp0bin\kairos.exe" live --mode auto --source synthetic --seconds 12 --semantic-stress --out "%~dp0benchmarks\live_v3_semantic_stress.json"
echo.
echo (Exit code: %ERRORLEVEL%)
pause
