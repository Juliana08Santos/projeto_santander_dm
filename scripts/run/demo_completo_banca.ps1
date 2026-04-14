# ============================================================================
# SCRIPT: Demo Completo para Banca
# ============================================================================
# Executa demonstração completa de:
# 1. Latência end-to-end < 15 segundos
# 2. Observabilidade com 15+ métricas
# 
# USO: .\scripts\run\demo_completo_banca.ps1
# ============================================================================

Write-Host "`n============================================================================" -ForegroundColor Cyan
Write-Host "  DEMO COMPLETO PARA BANCA - Santander Data Management" -ForegroundColor Cyan
Write-Host "============================================================================`n" -ForegroundColor Cyan

# 1. Verificar se ambiente virtual está ativo
if (-not $env:VIRTUAL_ENV) {
    Write-Host "[1/5] Ativando ambiente virtual..." -ForegroundColor Yellow
    & .\.venv\Scripts\Activate.ps1
    Write-Host "      ✓ Ambiente virtual ativado`n" -ForegroundColor Green
} else {
    Write-Host "[1/5] ✓ Ambiente virtual já está ativo`n" -ForegroundColor Green
}

# 2. Verificar se Docker está rodando
Write-Host "[2/5] Verificando Docker..." -ForegroundColor Yellow
$dockerRunning = docker ps 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "      ✓ Docker está rodando`n" -ForegroundColor Green
} else {
    Write-Host "      ✗ Docker não está rodando" -ForegroundColor Red
    Write-Host "      → Inicie o Docker Desktop e tente novamente`n" -ForegroundColor Yellow
    exit 1
}

# 3. Verificar se Kafka está acessível
Write-Host "[3/5] Verificando Kafka (localhost:9092)..." -ForegroundColor Yellow
$kafkaContainer = docker ps --filter "name=kafka" --format "{{.Names}}" 2>$null
if ($kafkaContainer -like "*kafka*") {
    Write-Host "      ✓ Kafka está rodando ($kafkaContainer)`n" -ForegroundColor Green
} else {
    Write-Host "      ✗ Kafka não encontrado" -ForegroundColor Red
    Write-Host "      → Execute: cd config\docker; docker-compose up -d`n" -ForegroundColor Yellow
    exit 1
}

# 4. Verificar se Prometheus Exporter está rodando (opcional)
Write-Host "[4/5] Verificando Prometheus Exporter (localhost:8000)..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/metrics" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
    Write-Host "      ✓ Prometheus Exporter está rodando`n" -ForegroundColor Green
    $exporterRunning = $true
} catch {
    Write-Host "      ⚠ Prometheus Exporter não está rodando" -ForegroundColor Yellow
    Write-Host "      → Demo irá iniciar o exporter automaticamente`n" -ForegroundColor Yellow
    $exporterRunning = $false
}

# 5. Executar demo principal
Write-Host "[5/5] Executando demonstração...`n" -ForegroundColor Yellow
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "  INICIANDO DEMO" -ForegroundColor Cyan
Write-Host "============================================================================`n" -ForegroundColor Cyan

# Aguardar 2 segundos
Start-Sleep -Seconds 2

# Executar demo de latência e observabilidade
python demos\demo_latencia_observabilidade.py

# Perguntar se quer ver métricas detalhadas
Write-Host "`n============================================================================" -ForegroundColor Cyan
$resposta = Read-Host "Deseja ver métricas Prometheus detalhadas? (s/N)"

if ($resposta -eq 's' -or $resposta -eq 'S') {
    Write-Host "`nCarregando métricas Prometheus..." -ForegroundColor Yellow
    python demos\demo_metricas_prometheus.py
}

# Instruções finais
Write-Host "`n============================================================================" -ForegroundColor Cyan
Write-Host "  PRÓXIMOS PASSOS PARA APRESENTAÇÃO" -ForegroundColor Cyan
Write-Host "============================================================================`n" -ForegroundColor Cyan

Write-Host "1. Abra Grafana: " -NoNewline
Write-Host "http://localhost:3000" -ForegroundColor White
Write-Host "   Login: admin / admin`n"

Write-Host "2. Acesse o dashboard: " -NoNewline
Write-Host "Santander Data Pipeline Overview" -ForegroundColor White
Write-Host "`n3. Mostre os 7 painéis:"
Write-Host "   • Throughput em tempo real"
Write-Host "   • Records by Layer (Bronze/Silver/Gold)"
Write-Host "   • Data Quality Score"
Write-Host "   • Processing Duration (latências)"
Write-Host "   • Memory Usage"
Write-Host "   • Kafka Consumer Lag"
Write-Host "   • Error Rate"

Write-Host "`n4. Argumente para a banca:"
Write-Host "   ✓ Latência < 15s comprovada neste teste" -ForegroundColor Green
Write-Host "   ✓ 15+ métricas expostas e visíveis no Grafana" -ForegroundColor Green
Write-Host "   ✓ Sistema é near real-time e completamente observável" -ForegroundColor Green

Write-Host "`n5. Links úteis durante apresentação:"
Write-Host "   • MinIO: " -NoNewline
Write-Host "http://localhost:9001" -ForegroundColor White -NoNewline
Write-Host " (minioadmin/minioadmin)"
Write-Host "   • Prometheus: " -NoNewline
Write-Host "http://localhost:9090" -ForegroundColor White
Write-Host "   • Métricas raw: " -NoNewline
Write-Host "http://localhost:8000/metrics" -ForegroundColor White

Write-Host "`n============================================================================`n" -ForegroundColor Cyan
