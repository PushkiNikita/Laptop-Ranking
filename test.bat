@echo off
chcp 866 >nul
REM ============================================================
REM  Запуск тестов (движок PROMETHEE + API)
REM ============================================================
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [ОШИБКА] Окружение .venv не найдено. Сначала запустите run.bat
    pause
    exit /b 1
)

echo ============================================================
echo   Запуск тестов сервиса подбора ноутбука
echo ============================================================
echo.

.venv\Scripts\python.exe -m pytest tests/ -v
set EXITCODE=%errorlevel%

echo.
if %EXITCODE%==0 (
    echo [OK] Все тесты пройдены.
) else (
    echo [ОШИБКА] Некоторые тесты не прошли (код %EXITCODE%).
)
pause
endlocal
exit /b %EXITCODE%
