@echo off
cd /d "%~dp0"
start "TCP Chat Server" cmd /k "py server.py"
start "TCP Chat App" pyw chat_app.pyw
