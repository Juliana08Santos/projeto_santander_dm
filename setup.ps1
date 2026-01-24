# Script de setup automatico - Projeto Santander
# PowerShell Script

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Projeto Santander - Setup Automatico" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Verificar Python
Write-Host "[1/3] Verificando instalacao do Python..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host $pythonVersion -ForegroundColor Green
} catch {
    Write-Host "ERRO: Python nao encontrado!" -ForegroundColor Red
    Write-Host "Por favor, instale Python 3.8+ e adicione ao PATH" -ForegroundColor Red
    Read-Host "Pressione Enter para sair"
    exit 1
}
Write-Host ""

# Instalar dependencias
Write-Host "[2/3] Instalando dependencias..." -ForegroundColor Yellow
Write-Host "Isso pode levar alguns minutos..." -ForegroundColor Gray
try {
    pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        throw "Falha na instalacao"
    }
} catch {
    Write-Host "ERRO: Falha ao instalar dependencias" -ForegroundColor Red
    Read-Host "Pressione Enter para sair"
    exit 1
}
Write-Host ""

# Verificar instalacao
Write-Host "[3/3] Verificando instalacao..." -ForegroundColor Yellow
pip list | Select-String "pandas|numpy|yfinance"
Write-Host ""

Write-Host "========================================" -ForegroundColor Green
Write-Host "Setup concluido com sucesso!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Proximos passos:" -ForegroundColor Cyan
Write-Host "1. Abra o VS Code nesta pasta" -ForegroundColor White
Write-Host "2. Execute o notebook: 01_extraction_refactored.ipynb" -ForegroundColor White
Write-Host ""
Write-Host "Ou execute via terminal:" -ForegroundColor Cyan
Write-Host "  python src/data_pipeline.py" -ForegroundColor White
Write-Host ""
Read-Host "Pressione Enter para sair"

# Scripts de deploy
