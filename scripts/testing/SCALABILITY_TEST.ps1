# Script de teste de Escalabilidade

Write-Host "`n===========================================" -ForegroundColor Cyan
Write-Host "  ESCALABILIDADE - Teste de Performance" -ForegroundColor Cyan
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
    if (-not $v) { throw "Python nao encontrado" }
}

Test-Step "Modulo scalability_benchmark.py existe" {
    if (-not (Test-Path "src/scalability_benchmark.py")) { throw "Arquivo nao encontrado" }
}

Test-Step "Dependencias instaladas" {
    python -c "import pandas, numpy, matplotlib, psutil" 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Dependencias faltando" }
}

Write-Host "`n[Executando benchmark rapido...]" -ForegroundColor Yellow
Write-Host "Testando com 1k e 10k registros..." -ForegroundColor Gray

$benchScript = @"
import sys
sys.path.insert(0, 'src')
from scalability_benchmark import ScalabilityBenchmark

benchmark = ScalabilityBenchmark()
results = benchmark.run_full_benchmark_suite(
    sizes=[1000, 10000],
    add_complexity=False
)

# Verifica resultados
if len(results) == 2:
    print(f"THROUGHPUT:{int(results[-1]['total_throughput_rows_s'])}")
    print(f"MEMORY:{results[-1]['memory_delta_mb']:.2f}")
    sys.exit(0)
else:
    sys.exit(1)
"@

$benchScript | Out-File -FilePath "temp_bench_test.py" -Encoding UTF8
$output = python temp_bench_test.py 2>&1
Remove-Item "temp_bench_test.py" -ErrorAction SilentlyContinue

Test-Step "Benchmark executou com sucesso" {
    $throughputMatch = $output | Select-String "THROUGHPUT:(\d+)"
    if (-not $throughputMatch) { throw "Benchmark nao retornou throughput" }
}

Test-Step "Metricas geradas" {
    $hasResults = Test-Path "data/benchmarks/benchmark_results_*.json"
    $hasCharts = Test-Path "data/benchmarks/benchmark_charts_*.png"
    $hasReport = Test-Path "data/benchmarks/benchmark_report_*.md"
    if (-not ($hasResults -and $hasCharts -and $hasReport)) {
        throw "Arquivos de saida nao encontrados"
    }
}

Test-Step "Graficos PNG criados" {
    $charts = Get-ChildItem "data/benchmarks" -Filter "*.png" -ErrorAction SilentlyContinue
    if ($charts.Count -eq 0) { throw "Nenhum grafico gerado" }
}

Test-Step "Relatorio MD criado" {
    $reports = Get-ChildItem "data/benchmarks" -Filter "*.md" -ErrorAction SilentlyContinue
    if ($reports.Count -eq 0) { throw "Nenhum relatorio gerado" }
}

Write-Host "`n===========================================" -ForegroundColor Cyan
Write-Host "  RESULTADO" -ForegroundColor Cyan
Write-Host "===========================================`n" -ForegroundColor Cyan
Write-Host "Passou: $testPassCount testes" -ForegroundColor Green
Write-Host "Falhou: $testFailCount testes" -ForegroundColor $(if ($testFailCount -gt 0) { "Red" } else { "Green" })

if ($testFailCount -eq 0) {
    Write-Host "`n[OK] SUCESSO!" -ForegroundColor Green
    
    # Mostra resultados disponíveis
    $latestResults = Get-ChildItem "data/benchmarks" -Filter "benchmark_results_*.json" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    $latestChart = Get-ChildItem "data/benchmarks" -Filter "benchmark_charts_*.png" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    $latestReport = Get-ChildItem "data/benchmarks" -Filter "benchmark_report_*.md" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    
    Write-Host "`nArquivos gerados:" -ForegroundColor Cyan
    if ($latestResults) {
        Write-Host "[DADOS] Metricas: $($latestResults.FullName)" -ForegroundColor White
    }
    if ($latestChart) {
        Write-Host "[CRESCIMENTO] Graficos: $($latestChart.FullName)" -ForegroundColor White
    }
    if ($latestReport) {
        Write-Host " Relatorio: $($latestReport.FullName)" -ForegroundColor White
    }
    
    # Extrair throughput do último benchmark
    $throughputLine = $output | Select-String "THROUGHPUT:(\d+)"
    if ($throughputLine) {
        $throughput = [int]($throughputLine -replace "THROUGHPUT:","")
        Write-Host "`nThroughput medido: $($throughput.ToString('N0')) linhas/segundo" -ForegroundColor Green
    }
    
    Write-Host "`nProximos passos:" -ForegroundColor Cyan
    Write-Host "1. Abrir graficos PNG para visualizar resultados"
    Write-Host "2. Ler relatorio MD com conclusoes"
    Write-Host "3. Usar metricas na apresentacao para banca"
    
} else {
    Write-Host "`n[ERRO] ALGUNS TESTES FALHARAM" -ForegroundColor Red
}

Write-Host "`n===========================================" -ForegroundColor Cyan
Write-Host "Gap #4 - ESCALABILIDADE implementado!" -ForegroundColor Green
Write-Host "===========================================`n" -ForegroundColor Cyan
