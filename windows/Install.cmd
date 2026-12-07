@echo off
setlocal DisableDelayedExpansion
cd /d "%SystemRoot%"
python.exe -I -c "import tkinter,sys;assert sys.version_info >= (3,9)" >nul 2>&1
if errorlevel 1 winget install --id Python.Python.3.12 -e --source winget
where yt-dlp.exe >nul 2>&1 || winget install --id yt-dlp.yt-dlp -e --source winget
where ffmpeg.exe >nul 2>&1 || winget install --id yt-dlp.FFmpeg -e --source winget
where deno.exe >nul 2>&1 || winget install --id DenoLand.Deno -e --source winget
echo Check messages above. After installation sign out and back in, then run Start.cmd.
pause
