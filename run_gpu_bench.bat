@echo off
setlocal
cd /d "%~dp0"
if not exist "%~dp0benchmarks" mkdir "%~dp0benchmarks"
echo === KAIROS v3.0.0 - GPU Benchmark ===
"%~dp0bin\kairos.exe" bench --gpu --out "%~dp0benchmarks\results_v3_gpu.json"
echo.
echo (Exit code: %ERRORLEVEL%)
pause
