@echo off
setlocal
title BUILD MATE - Idea analysis
py -3 "%~dp0idea_server.py"
if errorlevel 1 pause
