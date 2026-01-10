@echo off
echo ========================================
echo Projeto Santander - Setup Automatico
echo ========================================
echo.

echo [1/3] Verificando instalacao do Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERRO: Python nao encontrado!
    echo Por favor, instale Python 3.8+ e adicione ao PATH
    pause
    exit /b 1
)
python --version
echo.

echo [2/3] Instalando dependencias...
echo Isso pode levar alguns minutos...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERRO: Falha ao instalar dependencias
    pause
    exit /b 1
)
echo.

echo [3/3] Verificando instalacao...
pip list | findstr "pandas numpy yfinance"
echo.

echo ========================================
echo Setup concluido com sucesso!
echo ========================================
echo.
echo Proximos passos:
echo 1. Abra o VS Code nesta pasta
echo 2. Execute o notebook: 01_extraction_refactored.ipynb
echo.
echo Ou execute via terminal:
echo   python src/data_pipeline.py
echo.
pause

REM Instalacao atualizada
