# ============================================================================
# TESTE RÁPIDO: Executar Demo Agora
# ============================================================================
# Testa a demo completa AGORA para garantir que vai funcionar na apresentação
# USO: .\scripts\testing\teste_agora.ps1
# DURAÇÃO: 1 minuto
# ============================================================================

Write-Host "`n" -NoNewline
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "  TESTE RÁPIDO - Executar Demo AGORA" -ForegroundColor Cyan
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "`nEste script vai:" -ForegroundColor Yellow
Write-Host "  1. Verificar pré-requisitos (Docker, Kafka, etc.)" -ForegroundColor White
Write-Host "  2. Executar demo completa (latência + observabilidade)" -ForegroundColor White
Write-Host "  3. Validar resultado (latência <15s, métricas ≥15)" -ForegroundColor White
Write-Host "`nDuração estimada: 1 minuto`n" -ForegroundColor Yellow

$continuar = Read-Host "Continuar? (Enter para sim, N para não)"
if ($continuar -eq 'N' -or $continuar -eq 'n') {
    Write-Host "Teste cancelado.`n" -ForegroundColor Yellow
    exit 0
}

Write-Host "`n============================================================================" -ForegroundColor Cyan
Write-Host "  FASE 1: PRÉ-REQUISITOS" -ForegroundColor Cyan
Write-Host "============================================================================`n" -ForegroundColor Cyan

# 1. Ambiente virtual
Write-Host "[1/5] Verificando ambiente virtual..." -ForegroundColor Yellow
if (-not $env:VIRTUAL_ENV) {
    Write-Host "      ⚠ Ativando ambiente virtual..." -ForegroundColor Yellow
    & .\.venv\Scripts\Activate.ps1
    if ($env:VIRTUAL_ENV) {
        Write-Host "      ✓ Ambiente virtual ativado`n" -ForegroundColor Green
    } else {
        Write-Host "      ✗ Falha ao ativar ambiente virtual" -ForegroundColor Red
        Write-Host "      → Execute: .\setup.ps1`n" -ForegroundColor Yellow
        exit 1
    }
} else {
    Write-Host "      ✓ Ambiente virtual já está ativo`n" -ForegroundColor Green
}

# 2. Docker
Write-Host "[2/5] Verificando Docker..." -ForegroundColor Yellow
$dockerRunning = docker ps 2>$null
if ($LASTEXITCODE -eq 0) {
    $containerCount = (docker ps --format "{{.Names}}" | Measure-Object -Line).Lines
    Write-Host "      ✓ Docker rodando ($containerCount containers ativos)`n" -ForegroundColor Green
} else {
    Write-Host "      ✗ Docker não está rodando" -ForegroundColor Red
    Write-Host "      → Inicie Docker Desktop e tente novamente`n" -ForegroundColor Yellow
    exit 1
}

# 3. Kafka
Write-Host "[3/5] Verificando Kafka..." -ForegroundColor Yellow
$kafkaContainer = docker ps --filter "name=kafka" --format "{{.Names}}" 2>$null | Select-String "kafka"
if ($kafkaContainer) {
    Write-Host "      ✓ Kafka está rodando`n" -ForegroundColor Green
} else {
    Write-Host "      ✗ Kafka não encontrado" -ForegroundColor Red
    Write-Host "      → Iniciando containers..." -ForegroundColor Yellow
    Push-Location
    Set-Location config\docker
    docker-compose up -d
    Pop-Location
    Write-Host "      → Aguardando 30 segundos para Kafka inicializar..." -ForegroundColor Yellow
    Start-Sleep -Seconds 30
}

# 4. MinIO
Write-Host "[4/5] Verificando MinIO..." -ForegroundColor Yellow
$minioContainer = docker ps --filter "name=minio" --format "{{.Names}}" 2>$null | Select-String "minio"
if ($minioContainer) {
    Write-Host "      ✓ MinIO está rodando`n" -ForegroundColor Green
} else {
    Write-Host "      ⚠ MinIO não está rodando (será iniciado pelo Docker Compose)" -ForegroundColor Yellow
}

# 5. Dependências Python
Write-Host "[5/5] Verificando dependências Python..." -ForegroundColor Yellow
$missingPackages = @()
$requiredPackages = @("kafka", "requests", "colorama", "pandas", "minio")

foreach ($package in $requiredPackages) {
    $packageName = $package.Replace("-", "_")
    $installed = python -c "import $packageName" 2>&1
    if ($LASTEXITCODE -ne 0) {
        $missingPackages += $package
    }
}

if ($missingPackages.Count -eq 0) {
    Write-Host "      ✓ Todas as dependências instaladas`n" -ForegroundColor Green
} else {
    Write-Host "      ⚠ Instalando dependências faltantes..." -ForegroundColor Yellow
    pip install -q $missingPackages
    Write-Host "      ✓ Dependências instaladas`n" -ForegroundColor Green
}

# EXECUTAR DEMO
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "  FASE 2: EXECUTANDO DEMO COMPLETA" -ForegroundColor Cyan
Write-Host "============================================================================`n" -ForegroundColor Cyan

Write-Host "Iniciando demonstração..." -ForegroundColor Yellow
Write-Host "(Isso levará ~30 segundos)`n" -ForegroundColor Cyan

# Executar demo
$demoOutput = python demos\demo_latencia_observabilidade.py 2>&1

# Mostrar output
$demoOutput | ForEach-Object { Write-Host $_ }

# ANÁLISE DO RESULTADO
Write-Host "`n============================================================================" -ForegroundColor Cyan
Write-Host "  FASE 3: ANÁLISE DO RESULTADO" -ForegroundColor Cyan
Write-Host "============================================================================`n" -ForegroundColor Cyan

# Extrair latencia
$latenciaLine = $demoOutput | Select-String "Tempo total.*segundos"
if ($latenciaLine) {
    $latenciaMatch = $latenciaLine -match "(\d+\.\d+) segundos"
    if ($latenciaMatch) {
        $latencia = [double]$Matches[1]
        
        if ($latencia -lt 15) {
            Write-Host "(OK) Latencia: " -NoNewline -ForegroundColor Green
            Write-Host "$latencia segundos " -NoNewline
            Write-Host "(menor que 15s) OK" -ForegroundColor Green
        } else {
            Write-Host "(AVISO) Latencia: " -NoNewline -ForegroundColor Yellow
            Write-Host "$latencia segundos " -NoNewline
            Write-Host "(maior que 15s - execute novamente)" -ForegroundColor Yellow
        }
    }
} else {
    Write-Host "(AVISO) Nao foi possivel extrair latencia do output" -ForegroundColor Yellow
}

# Extrair metricas
$metricsLine = $demoOutput | Select-String "Metricas expostas:"
if ($metricsLine) {
    $metricsMatch = $metricsLine -match "(\d+) \(meta"
    if ($metricsMatch) {
        $metricsCount = [int]$Matches[1]
        
        if ($metricsCount -ge 15) {
            Write-Host "(OK) Metricas: " -NoNewline -ForegroundColor Green
            Write-Host "$metricsCount expostas " -NoNewline
            Write-Host "(maior ou igual a 15) OK" -ForegroundColor Green
        } else {
            Write-Host "(AVISO) Metricas: " -NoNewline -ForegroundColor Yellow
            Write-Host "$metricsCount expostas " -NoNewline
            Write-Host "(menor que 15 - pipeline precisa rodar mais tempo)" -ForegroundColor Yellow
        }
    }
} else {
    Write-Host "(AVISO) Nao foi possivel extrair contagem de metricas" -ForegroundColor Yellow
}

# Verificar Grafana
Write-Host "`nVerificando Grafana..." -ForegroundColor Yellow
try {
    $grafanaResponse = Invoke-WebRequest -Uri "http://localhost:3000/api/health" -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
    Write-Host "(OK) Grafana esta acessivel: " -NoNewline -ForegroundColor Green
    Write-Host "http://localhost:3000" -ForegroundColor White
} catch {
    Write-Host "(AVISO) Grafana nao esta acessivel" -ForegroundColor Yellow
    Write-Host "  -> URL: http://localhost:3000 (verifique manualmente)" -ForegroundColor Cyan
}

# RESULTADO FINAL
Write-Host "`n============================================================================" -ForegroundColor Cyan
Write-Host "  RESULTADO FINAL" -ForegroundColor Cyan
Write-Host "============================================================================`n" -ForegroundColor Cyan

$sucessoCompleto = $true

# Verificar latencia
if ($latencia -and $latencia -lt 15) {
    Write-Host "  (OK) Latencia menor que 15s" -ForegroundColor Green
} else {
    Write-Host "  (AVISO) Latencia maior ou igual a 15s ou nao medida" -ForegroundColor Yellow
    $sucessoCompleto = $false
}

# Verificar metricas
if ($metricsCount -and $metricsCount -ge 15) {
    Write-Host "  (OK) Metricas maior ou igual a 15" -ForegroundColor Green
} else {
    Write-Host "  (AVISO) Metricas menor que 15 ou nao contadas" -ForegroundColor Yellow
    $sucessoCompleto = $false
}

# Verificar Grafana
if ($grafanaResponse) {
    Write-Host "  (OK) Grafana acessivel" -ForegroundColor Green
} else {
    Write-Host "  (AVISO) Grafana nao verificado" -ForegroundColor Yellow
}

Write-Host ""

if ($sucessoCompleto) {
    Write-Host "============================================================================" -ForegroundColor Green
    Write-Host "  *** DEMO ESTA PRONTA PARA APRESENTACAO ***" -ForegroundColor Green
    Write-Host "============================================================================" -ForegroundColor Green
    Write-Host "`nProximos passos:" -ForegroundColor Cyan
    Write-Host "  1. Leia: demos\GUIA_APRESENTACAO.md" -ForegroundColor White
    Write-Host "  2. Imprima: demos\COLA_APRESENTACAO.md" -ForegroundColor White
    Write-Host "  3. Estude: demos\PERGUNTAS_DEMO.md" -ForegroundColor White
    Write-Host "  4. Pratique 2-3x antes da banca" -ForegroundColor White
    Write-Host "`nComando para apresentacao:" -ForegroundColor Cyan
    Write-Host "  .\scripts\run\demo_completo_banca.ps1" -ForegroundColor White
} else {
    Write-Host "============================================================================" -ForegroundColor Yellow
    Write-Host "  (AVISO) DEMO TEVE ALGUNS PROBLEMAS" -ForegroundColor Yellow
    Write-Host "============================================================================" -ForegroundColor Yellow
    Write-Host "`nO que fazer:" -ForegroundColor Cyan
    Write-Host "  1. Execute novamente (primeira vez pode ser lenta):" -ForegroundColor White
    Write-Host '     .\scripts\testing\teste_agora.ps1' -ForegroundColor Cyan
    Write-Host "`n  2. Se persistir, reinicie containers:" -ForegroundColor White
    Write-Host '     cd config\docker' -ForegroundColor Cyan
    Write-Host '     docker-compose restart' -ForegroundColor Cyan
    Write-Host '     cd ..\..  ' -ForegroundColor Cyan
    Write-Host "`n  3. Se ainda falhar, execute setup completo:" -ForegroundColor White
    Write-Host '     .\setup.ps1' -ForegroundColor Cyan
}

Write-Host ""
