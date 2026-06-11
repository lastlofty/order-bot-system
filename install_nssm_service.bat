@echo off
chcp 65001 >nul
title Установка службы ботов
setlocal enabledelayedexpansion

echo ========================================
echo    Установка службы Telegram ботов
echo ========================================
echo.

set "TASK_NAME=TelegramBotService"
set "PYTHON_PATH=C:\Users\ohotn\AppData\Local\Programs\Python\Python311\python.exe"
set "SCRIPT_PATH=%~dp0bot_service.py"
set "WORK_DIR=%~dp0"

echo [1/3] Проверка файлов...
if not exist "%PYTHON_PATH%" (
    echo ❌ Python не найден: %PYTHON_PATH%
    pause
    exit /b 1
)

if not exist "%SCRIPT_PATH%" (
    echo ❌ bot_service.py не найден: %SCRIPT_PATH%
    pause
    exit /b 1
)

echo ✅ Файлы найдены

echo.
echo [2/3] Удаление старой задачи...
schtasks /delete /tn "%TASK_NAME%" /f >nul 2>&1

echo.
echo [3/3] Создание новой задачи...

:: Создаем XML файл для задачи
set "XML_FILE=%TEMP%\telegram_bot_task.xml"

(
echo ^<?xml version="1.0" encoding="UTF-16"?^>
echo ^<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task"^>
echo   ^<RegistrationInfo^>
echo     ^<Description^>Сервис Telegram ботов для приема заказов 24/7^</Description^>
echo   ^</RegistrationInfo^>
echo   ^<Triggers^>
echo     ^<BootTrigger^>
echo       ^<Enabled^>true^</Enabled^>
echo     ^</BootTrigger^>
echo   ^</Triggers^>
echo   ^<Principals^>
echo     ^<Principal id="Author"^>
echo       ^<UserId^>S-1-5-18^</UserId^>
echo       ^<RunLevel^>HighestAvailable^</RunLevel^>
echo     ^</Principal^>
echo   ^</Principals^>
echo   ^<Settings^>
echo     ^<MultipleInstancesPolicy^>IgnoreNew^</MultipleInstancesPolicy^>
echo     ^<DisallowStartIfOnBatteries^>false^</DisallowStartIfOnBatteries^>
echo     ^<StopIfGoingOnBatteries^>false^</StopIfGoingOnBatteries^>
echo     ^<AllowHardTerminate^>true^</AllowHardTerminate^>
echo     ^<StartWhenAvailable^>true^</StartWhenAvailable^>
echo     ^<RunOnlyIfNetworkAvailable^>false^</RunOnlyIfNetworkAvailable^>
echo     ^<IdleSettings^>
echo       ^<StopOnIdleEnd^>false^</StopOnIdleEnd^>
echo       ^<RestartOnIdle^>false^</RestartOnIdle^>
echo     ^</IdleSettings^>
echo     ^<AllowStartOnDemand^>true^</AllowStartOnDemand^>
echo     ^<Enabled^>true^</Enabled^>
echo     ^<Hidden^>false^</Hidden^>
echo     ^<RunOnlyIfIdle^>false^</RunOnlyIfIdle^>
echo     ^<WakeToRun^>false^</WakeToRun^>
echo     ^<ExecutionTimeLimit^>PT0S^</ExecutionTimeLimit^>
echo     ^<Priority^>7^</Priority^>
echo     ^<RestartOnFailure^>
echo       ^<Interval^>PT1M^</Interval^>
echo       ^<Count^>5^</Count^>
echo     ^</RestartOnFailure^>
echo   ^</Settings^>
echo   ^<Actions Context="Author"^>
echo     ^<Exec^>
echo       ^<Command^>%PYTHON_PATH%^</Command^>
echo       ^<Arguments^>"%SCRIPT_PATH%"^</Arguments^>
echo       ^<WorkingDirectory^>%WORK_DIR%^</WorkingDirectory^>
echo     ^</Exec^>
echo   ^</Actions^>
echo ^</Task^>
) > "%XML_FILE%"

:: Создаем задачу из XML
schtasks /create /tn "%TASK_NAME%" /xml "%XML_FILE%" /f

:: Удаляем временный файл
del "%XML_FILE%" >nul 2>&1

echo.
echo ========================================
echo ✅ Задача успешно установлена!
echo.
echo Запуск задачи...
schtasks /run /tn "%TASK_NAME%"

timeout /t 3 /nobreak >nul

echo.
echo Статус задачи:
schtasks /query /tn "%TASK_NAME%" /fo list | findstr /i "Status State"

echo.
echo ========================================
echo 📝 Логи: %WORK_DIR%bot_service.log
echo.
echo Команды управления:
echo   schtasks /run /tn "%TASK_NAME%"      - запустить
echo   schtasks /end /tn "%TASK_NAME%"      - остановить
echo   schtasks /query /tn "%TASK_NAME%"    - статус
echo ========================================
pause