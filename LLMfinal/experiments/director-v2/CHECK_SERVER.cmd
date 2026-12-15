@echo off
setlocal
title BUILD MATE v2 - read-only server check
py -3 "%~dp0check_server.py"
pause
