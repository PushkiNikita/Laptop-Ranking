@echo off
chcp 866 >nul
REM ============================================================
REM  Запуск сервиса подбора ноутбука (PROMETHEE II)
REM  Курсовая работа по дисциплине СППР
REM ============================================================
setlocal

cd /d "%~dp0"

set HOST=127.0.0.1
set PORT=8000

echo ============================================================
echo   Сервис подбора ноутбука (метод PROMETHEE)
echo ============================================================
echo.

REM --- Проверка наличия Python ---------------------------------
where python >nul 2>nul
if errorlevel 1 (
    echo [ОШИБКА] Python не найден в PATH.
    echo Установите Python 3.10+ и добавьте его в PATH.
    pause
    exit /b 1
)

REM --- Виртуальное окружение -----------------------------------
if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Создание виртуального окружения .venv ...
    python -m venv .venv
    if errorlevel 1 (
        echo [ОШИБКА] Не удалось создать виртуальное окружение.
        pause
        exit /b 1
    )
) else (
    echo [1/3] Виртуальное окружение .venv уже существует.
)

set PY=.venv\Scripts\python.exe

REM --- Установка зависимостей ---------------------------------
echo [2/3] Проверка и установка зависимостей ...
"%PY%" -m pip install --upgrade pip >nul 2>nul
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ОШИБКА] Не удалось установить зависимости.
    pause
    exit /b 1
)

REM --- Запуск сервера -----------------------------------------
echo.
echo [3/3] Запуск сервера на http://%HOST%:%PORT%
echo       Веб-интерфейс:  http://%HOST%:%PORT%/
echo       Документация:   http://%HOST%:%PORT%/docs
echo.
echo       Для остановки нажмите Ctrl+C
echo.

REM Открываем браузер через пару секунд после старта сервера.
start "" cmd /c "timeout /t 3 /nobreak >nul & start http://%HOST%:%PORT%/"

"%PY%" -m uvicorn app.main:app --host %HOST% --port %PORT%

echo.
echo Сервер остановлен.
pause
endlocal
