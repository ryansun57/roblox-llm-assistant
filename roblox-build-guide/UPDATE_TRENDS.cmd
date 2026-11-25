@echo off
setlocal
title BUILD MATE - Refresh public Roblox data
py -3 "%~dp0fetch_public.py"
if errorlevel 1 goto failed
py -3 "%~dp0build.py"
if errorlevel 1 goto failed
echo Updated. Close and reopen index.html to see the new observation time.
pause
exit /b 0
:failed
echo Refresh failed. The previous index.html was preserved.
pause
exit /b 1
