@echo off
setlocal
title BUILD MATE - compare corrected prompts
py -3 "%~dp0start_prompt_ablation.py"
pause
