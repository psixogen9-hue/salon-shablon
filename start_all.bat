@echo off
cd /d "%~dp0"

echo Starting WebApp server...
start "WebApp Server" cmd /k ".\venv\Scripts\python.exe webapp\server.py"

echo Starting Cloudflare tunnel...
start "Cloudflared Tunnel" cmd /k ".\cloudflared.exe tunnel --url http://localhost:8080"

echo Starting main bot...
start "Main Bot" cmd /k ".\venv\Scripts\python.exe bot.py"

echo Starting admin bot...
start "Admin Bot" cmd /k "cd /d admin_bot_project && ..\venv\Scripts\python.exe bot.py"

echo.
echo All services started in separate windows.
echo IMPORTANT: copy the new trycloudflare URL from "Cloudflared Tunnel" window
echo and put it into WEBAPP_URL in config.py, then restart Main Bot window.
