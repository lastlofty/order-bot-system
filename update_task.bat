@echo off
chcp 65001 >nul
set "TASK_NAME=TelegramBotService"
set "VBS_PATH=%~dp0run_bot_hidden.vbs"

echo Остановка задачи...
schtasks /end /tn "%TASK_NAME%" >nul 2>&1

echo Обновление задачи...
schtasks /change /tn "%TASK_NAME%" /tr "%VBS_PATH%"

echo Запуск задачи...
schtasks /run /tn "%TASK_NAME%"

echo.
echo ✅ Задача обновлена и запущена!
echo.
schtasks /query /tn "%TASK_NAME%" /fo list | findstr /i "Status"
pause