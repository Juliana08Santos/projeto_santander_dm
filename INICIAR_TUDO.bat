@echo off
REM Script completo: Instala e executa tudo de uma vez
echo ================================================
echo Projeto Santander - Setup e Execucao Completa
echo ================================================
echo.
echo Este script vai:
echo 1. Instalar todas as dependencias
echo 2. Executar o pipeline completo
echo 3. Mostrar os resultados
echo.
echo Tempo estimado: 7-15 minutos
echo.
pause

echo.
echo ========================================
echo ETAPA 1: INSTALACAO
echo ========================================
call instalar.bat
if errorlevel 1 (
    echo ERRO no setup!
    pause
    exit /b 1
)

echo.
echo ========================================
echo ETAPA 2: EXECUCAO DO PIPELINE
echo ========================================
call executar.bat
if errorlevel 1 (
    echo ERRO na execucao!
    pause
    exit /b 1
)

echo.
echo ================================================
echo SUCESSO! Projeto configurado e executado
echo ================================================
echo.
echo Voce pode agora:
echo 1. Abrir os notebooks no VS Code para ver detalhes
echo 2. Explorar os dados em: data/bronze, data/silver, data/gold
echo 3. Rodar os testes: testar.bat
echo.
pause
