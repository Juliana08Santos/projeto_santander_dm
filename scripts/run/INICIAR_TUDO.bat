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
call ..\setup\instalar.bat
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
echo ========================================
echo ETAPA 3: EXECUCAO AUTOMATICA DOS NOTEBOOKS
echo ========================================
echo.
echo Deseja executar todos os notebooks automaticamente?
echo (Isso vai gerar todas as visualizacoes e analises)
echo.
choice /C SN /M "Executar notebooks agora? (S/N)"
if errorlevel 2 goto pular_notebooks
if errorlevel 1 goto executar_notebooks

:executar_notebooks
python executar_notebooks.py
if errorlevel 1 (
    echo.
    echo AVISO: Alguns notebooks falharam
    echo Verifique os logs acima para detalhes
)
goto fim

:pular_notebooks
echo Notebooks nao executados - voce pode executa-los depois com: executar_notebooks.bat

:fim
echo.
echo ================================================
echo SUCESSO! Projeto configurado e executado
echo ================================================
echo.
echo Voce pode agora:
echo 1. Ver os notebooks ja executados com todas as visualizacoes
echo 2. Explorar os dados em: data/bronze, data/silver, data/gold
echo 3. Rodar os testes: testar.bat
echo 4. Re-executar notebooks: executar_notebooks.bat
echo.
pause
