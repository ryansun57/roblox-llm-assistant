@echo off
setlocal
title BUILD MATE - Conversation
py -3 "%~dp0chat_server.py"
if errorlevel 1 pause
