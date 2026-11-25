@echo off
setlocal
title BUILD MATE - Ubuntu model tunnel
py -3 "%~dp0model-bridge\connect_model.py"
if errorlevel 1 pause
