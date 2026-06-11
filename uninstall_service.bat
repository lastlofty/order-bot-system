@echo off
chcp 65001 >nul
title Удаление службы Telegram Bot Manager

set SERVICE_NAME=TelegramBotService

echo Остановка службы...
sc stop %SERVICE_NAME%
timeout /t 3 /nobreak >nul

echo Удаление службы...
sc delete %SERVICE_NAME%

echo.
echo Служба удалена!
pause