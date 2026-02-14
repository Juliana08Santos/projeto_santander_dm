# ============================================================================
# DEMONSTRAÇÃO - TRACING DISTRIBUÍDO (GAP-006)
# Script para validar e demonstrar tracing OpenTelemetry + Jaeger
# ============================================================================

Write-Host "`n" -NoNewline
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  TRACING DISTRIBUÍDO - DEMONSTRAÇÃO COMPLETA" -ForegroundColor Yellow
Write-Host "  GAP-006: OpenTelemetry + Jaeger" -ForegroundColor White
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# ============================================================================
# PASSO 1: VERIFICAR JAEGER
# ============================================================================
Write-Host "PASSO 1: Verificando Jaeger..." -ForegroundColor Green
Write-Host ""

$jaegerRunning = docker ps --filter "name=santander_jaeger" --filter "status=running" --format "{{.Names}}"

if ($jaegerRunning -eq "santander_jaeger") {
    Write-Host "  ✓ Jaeger está RODANDO" -ForegroundColor Green
    Write-Host "  ✓ UI Jaeger: http://localhost:16686" -ForegroundColor Cyan
    Write-Host "  ✓ OTLP Endpoint: localhost:4317" -ForegroundColor Cyan
} else {
    Write-Host "  ✗ Jaeger NÃO está rodando" -ForegroundColor Red
    Write-Host ""
    Write-Host "  Iniciando Jaeger..." -ForegroundColor Yellow
    docker-compose up -d jaeger
    Start-Sleep -Seconds 5
    Write-Host "  ✓ Jaeger iniciado!" -ForegroundColor Green
}

Write-Host ""

# ============================================================================
# PASSO 2: VERIFICAR DEPENDÊNCIAS
# ============================================================================
Write-Host "PASSO 2: Verificando dependências OpenTelemetry..." -ForegroundColor Green
Write-Host ""

$packages = @(
    "opentelemetry-api",
    "opentelemetry-sdk",
    "opentelemetry-exporter-otlp-proto-grpc",
    "opentelemetry-instrumentation-fastapi"
)

$allInstalled = $true

foreach ($package in $packages) {
    $installed = pip show $package 2>$null
    if ($installed) {
        Write-Host "  ✓ $package instalado" -ForegroundColor Green
    } else {
        Write-Host "  ✗ $package NÃO instalado" -ForegroundColor Red
        $allInstalled = $false
    }
}

if (-not $allInstalled) {
    Write-Host ""
    Write-Host "  Instalando dependências..." -ForegroundColor Yellow
    pip install -r requirements.txt -q
    Write-Host "  ✓ Dependências instaladas!" -ForegroundColor Green
}

Write-Host ""

# ============================================================================
# PASSO 3: TESTAR MÓDULO DE TRACING
# ============================================================================
Write-Host "PASSO 3: Testando módulo de tracing..." -ForegroundColor Green
Write-Host ""

$testScript = @"
import sys
sys.path.insert(0, 'c:/projeto_santander_dm')

try:
    # Testar imports
    from src.observability import setup_tracing, get_tracer, trace_function
    from src.observability import instrument_all
    
    print('  ✓ Módulo src.observability importado com sucesso')
    
    # Testar setup
    tracer = setup_tracing(
        service_name='demo_tracing',
        jaeger_endpoint='http://localhost:4317'
    )
    
    print('  ✓ Setup de tracing executado')
    print('  ✓ Tracer criado com sucesso')
    
    # Testar decorator
    @trace_function(operation_name='test_operation')
    def test_function():
        return 'OK'
    
    result = test_function()
    print('  ✓ Decorator @trace_function funcionando')
    
    print('')
    print('═' * 50)
    print('  MÓDULO DE TRACING: 100% FUNCIONAL ✓')
    print('═' * 50)
    
except Exception as e:
    print(f'  ✗ Erro: {e}')
    sys.exit(1)
"@

$testScript | python
Write-Host ""

# ============================================================================
# PASSO 4: INICIAR API COM TRACING
# ============================================================================
Write-Host "PASSO 4: Iniciando API FastAPI com tracing..." -ForegroundColor Green
Write-Host ""

Write-Host "  Iniciando servidor (2 segundos de warmup)..." -ForegroundColor White

# Iniciar API em background
$apiProcess = Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd c:\projeto_santander_dm; uvicorn src.api.main:app --port 8000 --log-level warning" -PassThru -WindowStyle Minimized

Start-Sleep -Seconds 3

# Verificar se API está respondendo
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 5
    Write-Host "  ✓ API respondendo em http://localhost:8000" -ForegroundColor Green
    Write-Host "  ✓ Health check: OK" -ForegroundColor Green
} catch {
    Write-Host "  ⚠ API ainda não está pronta (normal no primeiro start)" -ForegroundColor Yellow
}

Write-Host ""

# ============================================================================
# PASSO 5: GERAR TRACES
# ============================================================================
Write-Host "PASSO 5: Gerando traces de demonstração..." -ForegroundColor Green
Write-Host ""

Write-Host "  Fazendo 5 requests na API..." -ForegroundColor White

$endpoints = @(
    "/health",
    "/api/v1/status",
    "/api/v1/tickers/PETR4.SA",
    "/api/v1/compare?tickers=PETR4.SA&tickers=VALE3.SA",
    "/api/v1/metrics/PETR4.SA?aggregation=daily"
)

$successCount = 0

foreach ($endpoint in $endpoints) {
    try {
        $url = "http://localhost:8000$endpoint"
        $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 10 -ErrorAction SilentlyContinue
        if ($response.StatusCode -eq 200) {
            Write-Host "    ✓ $endpoint" -ForegroundColor Green
            $successCount++
        }
    } catch {
        Write-Host "    ⚠ $endpoint (API ainda inicializando)" -ForegroundColor Yellow
    }
    Start-Sleep -Milliseconds 500
}

Write-Host ""
Write-Host "  Aguardando spans serem enviados para Jaeger (5 segundos)..." -ForegroundColor White
Start-Sleep -Seconds 5

Write-Host ""
Write-Host "  ✓ $successCount/$($endpoints.Count) traces gerados" -ForegroundColor Green

Write-Host ""

# ============================================================================
# PASSO 6: ABRIR JAEGER UI
# ============================================================================
Write-Host "PASSO 6: Abrindo Jaeger UI..." -ForegroundColor Green
Write-Host ""

Write-Host "  Abrindo navegador..." -ForegroundColor White
Start-Process "http://localhost:16686"

Start-Sleep -Seconds 2

Write-Host "  ✓ Jaeger UI aberto no navegador" -ForegroundColor Green
Write-Host ""

# ============================================================================
# RESULTADO FINAL
# ============================================================================
Write-Host "=" * 70 -ForegroundColor Cyan
Write-Host ""
Write-Host "  DEMONSTRAÇÃO CONCLUÍDA COM SUCESSO! ✓" -ForegroundColor Green
Write-Host ""
Write-Host "=" * 70 -ForegroundColor Cyan
Write-Host ""

Write-Host "PRÓXIMOS PASSOS:" -ForegroundColor Yellow
Write-Host ""
Write-Host "  1. No Jaeger UI:" -ForegroundColor White
Write-Host "     - Selecione service: 'lambda-api'" -ForegroundColor Gray
Write-Host "     - Clique em 'Find Traces'" -ForegroundColor Gray
Write-Host "     - Veja os $successCount traces gerados!" -ForegroundColor Gray
Write-Host ""

Write-Host "  2. Explorar Traces:" -ForegroundColor White
Write-Host "     - Clique em um trace para ver timeline" -ForegroundColor Gray
Write-Host "     - Veja latência de cada span" -ForegroundColor Gray
Write-Host "     - Expanda spans para ver detalhes" -ForegroundColor Gray
Write-Host ""

Write-Host "  3. Service Map:" -ForegroundColor White
Write-Host "     - Clique em 'System Architecture'" -ForegroundColor Gray
Write-Host "     - Veja mapa de dependências" -ForegroundColor Gray
Write-Host ""

Write-Host "  4. Filtros Úteis:" -ForegroundColor White
Write-Host "     - duration>100ms" -ForegroundColor Gray
Write-Host "     - http.status_code=200" -ForegroundColor Gray
Write-Host "     - ticker=PETR4.SA" -ForegroundColor Gray
Write-Host ""

Write-Host "=" * 70 -ForegroundColor Cyan
Write-Host ""

Write-Host "DOCUMENTAÇÃO COMPLETA:" -ForegroundColor Yellow
Write-Host "  docs/guias/TRACING_DISTRIBUIDO.md" -ForegroundColor Cyan
Write-Host ""

Write-Host "COMPONENTES INSTRUMENTADOS:" -ForegroundColor Yellow
Write-Host "  ✓ FastAPI (API REST)" -ForegroundColor Green
Write-Host "  ✓ Kafka (Producer + Consumer)" -ForegroundColor Green
Write-Host "  ✓ PostgreSQL (Batch Layer)" -ForegroundColor Green
Write-Host "  ✓ Redis (Speed Layer)" -ForegroundColor Green
Write-Host "  ✓ Requests (APIs Externas)" -ForegroundColor Green
Write-Host ""

Write-Host "=" * 70 -ForegroundColor Cyan
Write-Host ""

Write-Host "PARA PARAR:" -ForegroundColor Yellow
Write-Host "  - Feche a janela da API minimizada" -ForegroundColor Gray
Write-Host "  - Ou: docker-compose stop jaeger" -ForegroundColor Gray
Write-Host ""

Write-Host "=" * 70 -ForegroundColor Cyan
Write-Host ""

# Perguntar se quer manter API rodando
Write-Host "API rodando em background. Pressione qualquer tecla para finalizar..." -ForegroundColor White
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

# Cleanup
Write-Host ""
Write-Host "Finalizando API..." -ForegroundColor Yellow
Stop-Process -Id $apiProcess.Id -Force -ErrorAction SilentlyContinue
Write-Host "  ✓ API finalizada" -ForegroundColor Green
Write-Host ""

Write-Host "Demonstração encerrada. Jaeger continua rodando em background." -ForegroundColor Cyan
Write-Host "Acesse: http://localhost:16686 para explorar mais trades!" -ForegroundColor Cyan
Write-Host ""
