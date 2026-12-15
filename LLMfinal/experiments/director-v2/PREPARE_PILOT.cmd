@echo off
setlocal
title BUILD MATE - prepare conversation pilot only
py -3 "%~dp0prepare_pilot_server.py"
pause
