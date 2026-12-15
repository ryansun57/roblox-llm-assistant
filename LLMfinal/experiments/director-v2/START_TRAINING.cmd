@echo off
setlocal
title BUILD MATE - bounded Qwen3 smoke and pilot
py -3 "%~dp0start_training_pipeline.py"
pause
