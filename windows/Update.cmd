@echo off
setlocal DisableDelayedExpansion
cd /d "%SystemRoot%"
winget upgrade --id yt-dlp.yt-dlp -e --source winget
winget upgrade --id DenoLand.Deno -e --source winget
winget upgrade --id yt-dlp.FFmpeg -e --source winget
pause
