@echo off
echo ========================================
echo Projeto Santander - Executar Pipeline
echo ========================================
echo.

echo Executando pipeline completo...
echo Isso pode levar de 5 a 10 minutos
echo.

python ..\..\src\data_pipeline.py

if errorlevel 1 (
    echo.
    echo ERRO: Falha na execucao do pipeline
    pause
    exit /b 1
)

echo.
echo ========================================
echo Pipeline executado com sucesso!
echo ========================================
echo.
echo Resultados salvos em:
echo - data/bronze/ (dados brutos)
echo - data/silver/ (dados limpos)
echo - data/gold/   (metricas agregadas)
echo.
pause
