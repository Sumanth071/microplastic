@echo off
title MicroPlastic AI - Stop Servers
echo Stopping MicroPlastic AI Backend and Frontend servers...

taskkill /FI "WINDOWTITLE eq MicroPlastic Backend*" /T /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq MicroPlastic Frontend*" /T /F >nul 2>&1

echo Done. Both server windows have been stopped.
timeout /t 2 /nobreak >nul
