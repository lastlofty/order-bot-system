@echo off
set SERVICE_NAME=TelegramBotService
set NSSM_PATH=%~dp0nssm.exe

echo Остановка службы...
%NSSM_PATH% stop %SERVICE_NAME%

echo Удаление службы...
%NSSM_PATH% remove %SERVICE_NAME% confirm

echo Служба удалена!
pause