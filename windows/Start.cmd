@echo off
setlocal DisableDelayedExpansion
cd /d "%SystemRoot%"
python.exe -I "%~dp0video.py"
if errorlevel 1 (echo Run Install.cmd and try again. & pause)
