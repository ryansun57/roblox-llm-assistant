@echo off
cd /d "%~dp0"
py -3 "%~dp0web_server.py"
if errorlevel 1 pause
