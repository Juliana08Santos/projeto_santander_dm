@echo off
echo ========================================
echo Executar Todos os Notebooks
echo ========================================
echo.

echo Executando notebooks automaticamente...
python executar_notebooks.py

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ========================================
    echo SUCESSO! Todos os notebooks executados
    echo ========================================
) else (
    echo.
    echo ========================================
    echo AVISO: Alguns notebooks falharam
    echo ========================================
)

echo.
pause
