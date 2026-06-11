@echo off
chcp 65001 >nul
title Установка службы Telegram Bot Manager

echo ========================================
echo    Установка службы Telegram Bot Manager
echo ========================================
echo.

set SERVICE_NAME=TelegramBotService
set SERVICE_DISPLAY_NAME=Telegram Bot Manager Service
set PYTHON_PATH=C:\Users\ohotn\AppData\Local\Programs\Python\Python311\python.exe
set SCRIPT_PATH=%~dp0bot_service.py

echo [1/4] Проверка файлов...
if not exist "%PYTHON_PATH%" (
    echo ❌ Ошибка: Python не найден!
    echo Путь: %PYTHON_PATH%
    pause
    exit /b 1
)

if not exist "%SCRIPT_PATH%" (
    echo ❌ Ошибка: bot_service.py не найден!
    echo Путь: %SCRIPT_PATH%
    pause
    exit /b 1
)

echo ✅ Файлы найдены

echo.
echo [2/4] Остановка существующей службы...
sc stop %SERVICE_NAME% >nul 2>&1
sc delete %SERVICE_NAME% >nul 2>&1
timeout /t 2 /nobreak >nul

echo.
echo [3/4] Создание новой службы...
sc create %SERVICE_NAME% ^
    binPath="%PYTHON_PATH% %SCRIPT_PATH%" ^
    start=auto ^
    DisplayName="%SERVICE_DISPLAY_NAME%" ^
    type=own ^
    obj=LocalSystem

if errorlevel 1 (
    echo ❌ Ошибка создания службы!
    echo Запустите от имени Администратора!
    pause
    exit /b 1
)

echo ✅ Служба создана

echo.
echo [4/4] Настройка службы...
sc description %SERVICE_NAME% "Сервис для круглосуточной работы Telegram ботов. Автоматический перезапуск при сбоях."
sc failure %SERVICE_NAME% reset=86400 actions=restart/30000/restart/30000/restart/30000
sc config %SERVICE_NAME% start=auto

echo.
echo Запуск службы...
sc start %SERVICE_NAME%

if errorlevel 1 (
    echo ⚠️ Служба создана, но не запустилась.
    echo Проверьте настройки в bot_config.json
) else (
    echo ✅ Служба успешно запущена!
)

echo.
echo ========================================
echo Установка завершена!
echo.
echo Статус службы:
sc query %SERVICE_NAME% | findstr STATE
echo.
echo Команды управления:
echo   sc stop %SERVICE_NAME%     - остановить
echo   sc start %SERVICE_NAME%    - запустить
echo   sc query %SERVICE_NAME%    - статус
echo ========================================
echo.
echo 📝 Логи: %~dp0bot_service.log
echo.
pause