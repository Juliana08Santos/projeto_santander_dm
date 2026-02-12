@echo off
echo ========================================
echo Projeto Santander - Executar Testes
echo ========================================
echo.

echo Executando testes automatizados...
echo.

pytest ..\..\tests\test_pipeline.py -v

if errorlevel 1 (
    echo.
    echo AVISO: Alguns testes falharam
) else (
    echo.
    echo ========================================
    echo Todos os testes passaram!
    echo ========================================
)

echo.
pause
