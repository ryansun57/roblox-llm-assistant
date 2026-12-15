@echo off
cd /d "%~dp0"
py -3 "%~dp0connect_auto.py"
if errorlevel 1 pause
