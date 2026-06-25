@echo off
chcp 65001 >nul
title Установка Генератора PDF-счетов

echo ============================================================
echo      Установка Генератора PDF-счетов
echo ============================================================
echo.

:: Проверка Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ОШИБКА] Python не найден. Установите Python 3.10+ с python.org
    pause
    exit /b 1
)
echo [OK] Python найден

:: Создание виртуальной среды
if not exist ".venv" (
    echo [*] Создаю виртуальную среду...
    python -m venv .venv
    if %errorlevel% neq 0 (
        echo [ОШИБКА] Не удалось создать виртуальную среду
        pause
        exit /b 1
    )
    echo [OK] Виртуальная среда создана
) else (
    echo [OK] Виртуальная среда уже существует
)

:: Установка зависимостей
echo [*] Устанавливаю зависимости (pandas, pdfkit)...
call .venv\Scripts\pip install pandas pdfkit
if %errorlevel% neq 0 (
    echo [ОШИБКА] Не удалось установить зависимости
    pause
    exit /b 1
)
echo [OK] Зависимости установлены

:: Проверка wkhtmltopdf
where wkhtmltopdf >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [ВНИМАНИЕ] wkhtmltopdf не найден.
    echo pdfkit требует wkhtmltopdf для генерации PDF.
    echo.
    echo Хотите установить wkhtmltopdf через winget? (рекомендуется)
    echo.
    choice /c ДН /m "Установить wkhtmltopdf"
    if %errorlevel% equ 1 (
        echo [*] Устанавливаю wkhtmltopdf...
        winget install --id wkhtmltopdf.wkhtmltox --exact --silent --accept-package-agreements
        if %errorlevel% equ 0 (
            echo [OK] wkhtmltopdf установлен
        ) else (
            echo [ОШИБКА] Не удалось установить wkhtmltopdf
            echo Скачайте вручную: https://wkhtmltopdf.org/downloads.html
        )
    ) else (
        echo [*] Пропускаю установку wkhtmltopdf. Программа не будет работать.
    )
) else (
    echo [OK] wkhtmltopdf найден
)

echo.
echo ============================================================
echo      Установка завершена!
echo ============================================================
echo.
echo Для запуска программы выполните:
echo   .venv\Scripts\python src\invoice_pdf_generator.py
echo.
pause