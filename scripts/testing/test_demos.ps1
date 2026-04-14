# ============================================================================
# TESTE RÁPIDO: Validar Scripts de Demonstração
# ============================================================================
# Verifica se todos os scripts de demo estão funcionando antes da apresentação
# USO: .\scripts\testing\test_demos.ps1
# ============================================================================

Write-Host "`n============================================================================" -ForegroundColor Cyan
Write-Host "  TESTE DOS SCRIPTS DE DEMONSTRAÇÃO" -ForegroundColor Cyan
Write-Host "============================================================================`n" -ForegroundColor Cyan

$totalTests = 5
$passedTests = 0

# 1. Verificar arquivos existem
Write-Host "[1/$totalTests] Verificando se arquivos de demo existem..." -ForegroundColor Yellow

$demoFiles = @(
    "demos\demo_latencia_observabilidade.py",
    "demos\demo_metricas_prometheus.py",
    "demos\demo_mascaramento.py",
    "scripts\run\demo_completo_banca.ps1"
)

$allFilesExist = $true
foreach ($file in $demoFiles) {
    if (Test-Path $file) {
        Write-Host "      ✓ $file" -ForegroundColor Green
    } else {
        Write-Host "      ✗ $file (NÃO ENCONTRADO)" -ForegroundColor Red
        $allFilesExist = $false
    }
}

if ($allFilesExist) {
    Write-Host "`n      ✓ Todos os arquivos existem`n" -ForegroundColor Green
    $passedTests++
} else {
    Write-Host "`n      ✗ Alguns arquivos estão faltando`n" -ForegroundColor Red
}

# 2. Verificar dependências Python
Write-Host "[2/$totalTests] Verificando dependências Python..." -ForegroundColor Yellow

$pythonPackages = @("kafka-python", "requests", "colorama", "pandas")
$allPackagesInstalled = $true

foreach ($package in $pythonPackages) {
    $installed = python -c "import $($package.Replace('-', '_'))" 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "      ✓ $package instalado" -ForegroundColor Green
    } else {
        Write-Host "      ✗ $package NÃO instalado" -ForegroundColor Red
        $allPackagesInstalled = $false
    }
}

if ($allPackagesInstalled) {
    Write-Host "`n      ✓ Todas as dependências instaladas`n" -ForegroundColor Green
    $passedTests++
} else {
    Write-Host "`n      ✗ Algumas dependências faltando. Execute:" -ForegroundColor Red
    Write-Host "         pip install -r requirements.txt`n" -ForegroundColor Yellow
}

# 3. Verificar Docker
Write-Host "[3/$totalTests] Verificando Docker..." -ForegroundColor Yellow

$dockerRunning = docker ps 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "      ✓ Docker está rodando`n" -ForegroundColor Green
    $passedTests++
} else {
    Write-Host "      ✗ Docker não está rodando`n" -ForegroundColor Red
}

# 4. Verificar Kafka
Write-Host "[4/$totalTests] Verificando Kafka..." -ForegroundColor Yellow

$kafkaContainer = docker ps --filter "name=kafka" --format "{{.Names}}" 2>$null
if ($kafkaContainer -like "*kafka*") {
    Write-Host "      ✓ Kafka está rodando ($kafkaContainer)`n" -ForegroundColor Green
    $passedTests++
} else {
    Write-Host "      ✗ Kafka não está rodando" -ForegroundColor Red
    Write-Host "      → Execute: cd config\docker; docker-compose up -d`n" -ForegroundColor Yellow
}

# 5. Verificar Prometheus Exporter (opcional)
Write-Host "[5/$totalTests] Verificando Prometheus Exporter..." -ForegroundColor Yellow

try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/metrics" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
    Write-Host "      ✓ Prometheus Exporter está rodando`n" -ForegroundColor Green
    $passedTests++
} catch {
    Write-Host "      ⚠ Prometheus Exporter não está rodando (OK, demo inicia automaticamente)" -ForegroundColor Yellow
    Write-Host "      → Ou inicie manualmente: python src\observability\prometheus_exporter.py`n" -ForegroundColor Cyan
    $passedTests++  # Não é crítico
}

# RESULTADO FINAL
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "  RESULTADO DO TESTE" -ForegroundColor Cyan
Write-Host "============================================================================`n" -ForegroundColor Cyan

Write-Host "  Testes passados: $passedTests/$totalTests" -ForegroundColor White

if ($passedTests -eq $totalTests) {
    Write-Host "`n  ✓✓✓ TODOS OS TESTES PASSARAM ✓✓✓" -ForegroundColor Green
    Write-Host "  ✓ Demos estão prontas para apresentação!" -ForegroundColor Green
    Write-Host "`n  Próximo passo:" -ForegroundColor Cyan
    Write-Host "  .\scripts\run\demo_completo_banca.ps1`n" -ForegroundColor White
    exit 0
} elseif ($passedTests -ge 3) {
    Write-Host "`n  ⚠ ALGUNS TESTES FALHARAM (mas demos básicas funcionarão)" -ForegroundColor Yellow
    Write-Host "  → Verifique os itens marcados com ✗ acima`n" -ForegroundColor Yellow
    exit 0
} else {
    Write-Host "`n  ✗ MUITOS TESTES FALHARAM" -ForegroundColor Red
    Write-Host "  → Execute o setup completo:" -ForegroundColor Red
    Write-Host "     .\setup.ps1`n" -ForegroundColor White
    exit 1
}
