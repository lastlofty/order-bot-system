@echo off
set SERVICE_NAME=TelegramBotService

echo ========================================
echo Статус службы Telegram Bot Manager
echo ========================================
sc query %SERVICE_NAME%
echo.
echo Последние 10 строк лога:
echo ----------------------------------------
powershell -Command "Get-Content '%~dp0bot_service.log' -Tail 10"
echo ========================================
pause