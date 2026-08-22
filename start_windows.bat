@echo off
cd /d "%~dp0"
echo Starting FitForge AI in FREE local mode...
python run_free_server.py
if errorlevel 1 py run_free_server.py
pause
