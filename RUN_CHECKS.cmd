@echo off
setlocal
py -3 "%~dp0verify.py"
if errorlevel 1 pause
