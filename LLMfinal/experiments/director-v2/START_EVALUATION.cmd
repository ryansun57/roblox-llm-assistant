@echo off
setlocal
title BUILD MATE - compare base and LoRA answers
py -3 "%~dp0start_evaluation.py"
pause
