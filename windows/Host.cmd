@echo off
setlocal DisableDelayedExpansion
cd /d "%SystemRoot%"
python.exe -I "%~dp0bridge.py" "%~1"
