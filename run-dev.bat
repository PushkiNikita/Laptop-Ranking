@echo off
chcp 866 >nul
REM ============================================================
REM  Запуск сервиса в режиме разработки (автоперезагрузка)
REM ============================================================
setlocal
cd /d "%~dp0"

set HOST=127.0.0.1
set PORT=8000

if not exist ".venv\Scripts\python.exe" (
    echo [ОШИБКА] Окружение .venv не найдено. Сначала запустите run.bat
    pause
    exit /b 1
)

echo ============================================================
echo   Сервис подбора ноутбука (PROMETHEE) - режим разработки
echo   http://%HOST%:%PORT%/   (Ctrl+C для остановки)
echo ============================================================
echo.

.venv\Scripts\python.exe -m uvicorn app.main:app --host %HOST% --port %PORT% --reload
pause
endlocal
