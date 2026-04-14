# Script de Limpeza do Projeto Santander
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  LIMPEZA DO PROJETO SANTANDER" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

$remocoes = 0

Write-Host "=== 1. REMOVENDO MOCKS ===" -ForegroundColor Yellow
if (Test-Path "servidor_metricas_mock.py") {
    Remove-Item "servidor_metricas_mock.py" -Force
    Write-Host "OK Removido: servidor_metricas_mock.py" -ForegroundColor Green
    $remocoes++
}
if (Test-Path "servidor_metricas_simples.py") {
    Remove-Item "servidor_metricas_simples.py" -Force
    Write-Host "OK Removido: servidor_metricas_simples.py" -ForegroundColor Green
    $remocoes++
}
if (Test-Path "gerar_metricas.py") {
    Remove-Item "gerar_metricas.py" -Force
    Write-Host "OK Removido: gerar_metricas.py" -ForegroundColor Green
    $remocoes++
}

Write-Host "`n=== 2. REMOVENDO COVERAGE ===" -ForegroundColor Yellow
if (Test-Path ".coverage") {
    Remove-Item ".coverage" -Force
    Write-Host "OK Removido: .coverage" -ForegroundColor Green
    $remocoes++
}
if (Test-Path "coverage.xml") {
    Remove-Item "coverage.xml" -Force
    Write-Host "OK Removido: coverage.xml" -ForegroundColor Green
    $remocoes++
}
if (Test-Path "htmlcov") {
    Remove-Item "htmlcov" -Recurse -Force
    Write-Host "OK Removido: htmlcov/" -ForegroundColor Green
    $remocoes++
}

Write-Host "`n=== 3. REMOVENDO CACHES ===" -ForegroundColor Yellow
if (Test-Path "__pycache__") {
    Remove-Item "__pycache__" -Recurse -Force
    Write-Host "OK Removido: __pycache__" -ForegroundColor Green
    $remocoes++
}
if (Test-Path ".pytest_cache") {
    Remove-Item ".pytest_cache" -Recurse -Force
    Write-Host "OK Removido: .pytest_cache" -ForegroundColor Green
    $remocoes++
}

Write-Host "`n=== 4. REMOVENDO DEMOS ===" -ForegroundColor Yellow
if (Test-Path "demo_grafana_completa.py") {
    Remove-Item "demo_grafana_completa.py" -Force
    Write-Host "OK Removido: demo_grafana_completa.py" -ForegroundColor Green
    $remocoes++
}
if (Test-Path "demo_mascaramento.py") {
    Remove-Item "demo_mascaramento.py" -Force
    Write-Host "OK Removido: demo_mascaramento.py" -ForegroundColor Green
    $remocoes++
}
if (Test-Path "demo_stress_rapida.py") {
    Remove-Item "demo_stress_rapida.py" -Force
    Write-Host "OK Removido: demo_stress_rapida.py" -ForegroundColor Green
    $remocoes++
}
if (Test-Path "demos") {
    Remove-Item "demos" -Recurse -Force
    Write-Host "OK Removido: demos/" -ForegroundColor Green
    $remocoes++
}

Write-Host "`n=== 5. REMOVENDO TESTES REDUNDANTES ===" -ForegroundColor Yellow
if (Test-Path "teste_end_to_end.py") {
    Remove-Item "teste_end_to_end.py" -Force
    Write-Host "OK Removido: teste_end_to_end.py" -ForegroundColor Green
    $remocoes++
}
if (Test-Path "test_cloud_connections.py") {
    Remove-Item "test_cloud_connections.py" -Force
    Write-Host "OK Removido: test_cloud_connections.py" -ForegroundColor Green
    $remocoes++
}

Write-Host "`n=== 6. REMOVENDO CONFIGS DESNECESSARIAS ===" -ForegroundColor Yellow
if (Test-Path ".flake8") {
    Remove-Item ".flake8" -Force
    Write-Host "OK Removido: .flake8" -ForegroundColor Green
    $remocoes++
}
if (Test-Path "COMO_EXECUTAR_TESTE.txt") {
    Remove-Item "COMO_EXECUTAR_TESTE.txt" -Force
    Write-Host "OK Removido: COMO_EXECUTAR_TESTE.txt" -ForegroundColor Green
    $remocoes++
}

Write-Host "`n======================================" -ForegroundColor Cyan
Write-Host "LIMPEZA CONCLUIDA!" -ForegroundColor Green
Write-Host "Total removido: $remocoes arquivos/pastas" -ForegroundColor Green
Write-Host "======================================`n" -ForegroundColor Cyan
