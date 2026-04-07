@echo off
echo Stopping python and cloudflared processes...
taskkill /IM python.exe /F
taskkill /IM cloudflared.exe /F
echo Done.
