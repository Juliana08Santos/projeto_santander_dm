# TESTE DE PRODUCAO ROBUSTO
# Executa validacao completa para deploy em producao

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  TESTE ROBUSTO DE PRODUCAO" -ForegroundColor White
Write-Host "========================================`n" -ForegroundColor Cyan

Write-Host "Este teste valida:" -ForegroundColor Yellow
Write-Host "  - Erro & Recovery (3 testes)" -ForegroundColor Gray
Write-Host "  - Dados Corrompidos (3 testes)" -ForegroundColor Gray
Write-Host "  - Carga & Stress (3 testes)" -ForegroundColor Gray
Write-Host "  - Qualidade de Dados (3 testes)" -ForegroundColor Gray
Write-Host "  - Seguranca (2 testes)" -ForegroundColor Gray
Write-Host "  - Idempotencia (2 testes)" -ForegroundColor Gray
Write-Host "`n  TOTAL: 17 validacoes robustas`n" -ForegroundColor White

Write-Host "========================================`n" -ForegroundColor Cyan

# Verifica se containers estao rodando
Write-Host "[1/3] Verificando infraestrutura..." -ForegroundColor Yellow
$containers = docker ps --format "{{.Names}}" 2>$null

if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERRO] Docker nao esta rodando" -ForegroundColor Red
    Write-Host "Execute: docker compose up -d`n" -ForegroundColor Yellow
    exit 1
}

$required = @('kafka', 'postgres', 'minio')
$missing = @()

foreach ($service in $required) {
    if (-not ($containers -match $service)) {
        $missing += $service
    }
}

if ($missing.Count -gt 0) {
    Write-Host "[ERRO] Servicos faltando: $($missing -join ', ')" -ForegroundColor Red
    Write-Host "Execute: docker compose up -d`n" -ForegroundColor Yellow
    exit 1
}

Write-Host "  [OK] Todos os servicos necessarios estao ativos`n" -ForegroundColor Green

# Executa teste
Write-Host "[2/3] Executando testes robustos..." -ForegroundColor Yellow
Write-Host "  (Isso pode levar 2-3 minutos)`n" -ForegroundColor Gray

python test_producao_robusto.py

$exitCode = $LASTEXITCODE

Write-Host "`n[3/3] Finalizacao..." -ForegroundColor Yellow

if ($exitCode -eq 0) {
    Write-Host "`n========================================" -ForegroundColor Green
    Write-Host "  SISTEMA PRONTO PARA PRODUCAO" -ForegroundColor Green
    Write-Host "========================================`n" -ForegroundColor Green
    Write-Host "Todos os testes de robustez passaram!" -ForegroundColor White
    Write-Host "O sistema pode ser deployado com seguranca.`n" -ForegroundColor White
} else {
    Write-Host "`n========================================" -ForegroundColor Yellow
    Write-Host "  CORRECOES NECESSARIAS" -ForegroundColor Yellow
    Write-Host "========================================`n" -ForegroundColor Yellow
    Write-Host "Alguns testes falharam." -ForegroundColor White
    Write-Host "Revise os erros acima antes do deploy.`n" -ForegroundColor White
}

exit $exitCode
