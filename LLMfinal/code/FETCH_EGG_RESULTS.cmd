@echo off
cd /d "%~dp0"
py -3 "%~dp0fetch_egg_results.py"
pause
