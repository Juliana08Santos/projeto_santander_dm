# Script de teste Data Quality
Write-Host "`n===========================================" -ForegroundColor Cyan
Write-Host "  DATA QUALITY - Teste Completo" -ForegroundColor Cyan
Write-Host "===========================================`n" -ForegroundColor Cyan

$testPassCount = 0
$testFailCount = 0

function Test-Step {
    param([string]$Name, [scriptblock]$Test)
    Write-Host "[$Name]" -NoNewline -ForegroundColor Yellow
    try {
        & $Test
        Write-Host " OK" -ForegroundColor Green
        $script:testPassCount++
    } catch {
        Write-Host " FALHOU - $_" -ForegroundColor Red
        $script:testFailCount++
    }
}

Test-Step "Python instalado" {
    $v = python --version
    if (-not $v) { throw "Python não encontrado" }
}

Test-Step "Modulo data_quality.py existe" {
    if (-not (Test-Path "src/data_quality.py")) { throw "Arquivo nao encontrado" }
}

Test-Step "Modulo quality_dashboard.py existe" {
    if (-not (Test-Path "src/quality_dashboard.py")) { throw "Arquivo nao encontrado" }
}

Write-Host "`n[Executando data_quality.py...]" -ForegroundColor Yellow
python src/data_quality.py

Test-Step "Diretorios criados" {
    if (-not (Test-Path "data/quality")) { throw "Diretorio nao criado" }
}

Test-Step "Relatorio HTML gerado" {
    $r = Get-ChildItem "data/quality/reports" -Filter "*.html" -ErrorAction SilentlyContinue
    if ($r.Count -eq 0) { throw "Nenhum relatorio" }
}

Write-Host "`n[Gerando dashboard...]" -ForegroundColor Yellow
python src/quality_dashboard.py

Test-Step "Dashboard gerado" {
    $d = Get-ChildItem "data/quality/dashboards" -Filter "*.html" -ErrorAction SilentlyContinue
    if ($d.Count -eq 0) { throw "Nenhum dashboard" }
}

Write-Host "`n===========================================" -ForegroundColor Cyan
Write-Host "  RESULTADO" -ForegroundColor Cyan
Write-Host "===========================================`n" -ForegroundColor Cyan
Write-Host "Passou: $testPassCount testes" -ForegroundColor Green
Write-Host "Falhou: $testFailCount testes" -ForegroundColor $(if ($testFailCount -gt 0) { "Red" } else { "Green" })

if ($testFailCount -eq 0) {
    Write-Host "`n[OK] SUCESSO!" -ForegroundColor Green
    $latest = Get-ChildItem "data/quality/reports" -Filter "*.html" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($latest) {
        Write-Host " Relatorio: $($latest.FullName)" -ForegroundColor White
    }
} else {
    Write-Host "`n[ERRO] ALGUNS TESTES FALHARAM" -ForegroundColor Red
}
