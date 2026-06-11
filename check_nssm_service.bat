@echo off
set SERVICE_NAME=TelegramBotService
set NSSM_PATH=%~dp0nssm.exe

echo ========================================
echo Статус службы Telegram Bot Manager
echo ========================================
%NSSM_PATH% status %SERVICE_NAME%
echo.
echo Последние строки лога:
echo ----------------------------------------
powershell -Command "Get-Content '%~dp0bot_service.log' -Tail 15 -ErrorAction SilentlyContinue"
echo ========================================
pause