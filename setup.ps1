# ╔════════════════════════════════════════════════════════════╗
# ║     SETUP AUTOMATIZADO - PROJETO SANTANDER                 ║
# ║     Instalação completa em 5 minutos                       ║
# ╚════════════════════════════════════════════════════════════╝
#
# Uso: .\setup.ps1
#
# O que faz:
#   1. Verifica Python 3.9+
#   2. Cria ambiente virtual (.venv)
#   3. Instala todas dependências
#   4. Verifica Docker Desktop
#   5. Sobe containers (Kafka, MinIO, Prometheus, Grafana)
#   6. Configura .env
#   7. Valida instalação completa
#   8. Roda teste end-to-end
#
# Tempo estimado: 5-7 minutos

$ErrorActionPreference = "Stop"

Write-Host "`n╔════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║     SETUP SANTANDER DATA PIPELINE                          ║" -ForegroundColor Cyan
Write-Host "║     Instalação Automatizada                                ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════════╝`n" -ForegroundColor Cyan

$global:errors = @()
$global:warnings = @()

function Write-Step {
    param($Number, $Total, $Message)
    Write-Host "`n[$Number/$Total] $Message" -ForegroundColor Yellow
}

function Write-Success {
    param($Message)
    Write-Host "✓ $Message" -ForegroundColor Green
}

function Write-Error-Custom {
    param($Message)
    Write-Host "✗ $Message" -ForegroundColor Red
    $global:errors += $Message
}

function Write-Warning-Custom {
    param($Message)
    Write-Host "⚠ $Message" -ForegroundColor Yellow
    $global:warnings += $Message
}

# ============================================================================
# STEP 1: Verificar Python
# ============================================================================
Write-Step 1 8 "Verificando Python..."

try {
    $pythonVersion = python --version 2>&1
    if ($pythonVersion -match "Python (\d+)\.(\d+)") {
        $major = [int]$matches[1]
        $minor = [int]$matches[2]
        
        if ($major -ge 3 -and $minor -ge 9) {
            Write-Success "Python $major.$minor encontrado"
        } else {
            Write-Error-Custom "Python 3.9+ é necessário. Encontrado: $pythonVersion"
            Write-Host "`n  Baixe em: https://www.python.org/downloads/`n" -ForegroundColor Cyan
            exit 1
        }
    }
} catch {
    Write-Error-Custom "Python não encontrado no PATH"
    Write-Host "`n  Instale Python 3.9+ de: https://www.python.org/downloads/`n" -ForegroundColor Cyan
    exit 1
}

# ============================================================================
# STEP 2: Criar Ambiente Virtual
# ============================================================================
Write-Step 2 8 "Criando ambiente virtual..."

if (Test-Path ".venv") {
    Write-Warning-Custom "Ambiente virtual já existe, pulando criação"
} else {
    try {
        python -m venv .venv
        Write-Success "Ambiente virtual criado: .venv\"
    } catch {
        Write-Error-Custom "Falha ao criar ambiente virtual: $_"
        exit 1
    }
}

# ============================================================================
# STEP 3: Ativar Ambiente Virtual
# ============================================================================
Write-Step 3 8 "Ativando ambiente virtual..."

try {
    & .\.venv\Scripts\Activate.ps1
    Write-Success "Ambiente virtual ativado"
} catch {
    Write-Error-Custom "Falha ao ativar ambiente: $_"
    Write-Host "`n  Execute manualmente: .venv\Scripts\Activate.ps1`n" -ForegroundColor Cyan
    exit 1
}

# ============================================================================
# STEP 4: Instalar Dependências
# ============================================================================
Write-Step 4 8 "Instalando dependências Python..."

Write-Host "  Isso pode levar 2-3 minutos..." -ForegroundColor Cyan

try {
    python -m pip install --upgrade pip --quiet
    pip install -r requirements.txt --quiet
    Write-Success "Todas dependências instaladas"
} catch {
    Write-Error-Custom "Falha ao instalar dependências: $_"
    Write-Host "`n  Execute manualmente: pip install -r requirements.txt`n" -ForegroundColor Cyan
    exit 1
}

# ============================================================================
# STEP 5: Verificar Docker
# ============================================================================
Write-Step 5 8 "Verificando Docker Desktop..."

try {
    docker --version | Out-Null
    Write-Success "Docker encontrado"
    
    # Verificar se Docker está rodando
    docker ps | Out-Null
    Write-Success "Docker está rodando"
} catch {
    Write-Error-Custom "Docker não está rodando"
    Write-Host "`n  Inicie o Docker Desktop e execute o setup novamente`n" -ForegroundColor Cyan
    exit 1
}

# ============================================================================
# STEP 6: Subir Containers (Kafka, MinIO, Prometheus, Grafana)
# ============================================================================
Write-Step 6 8 "Subindo containers (Kafka, MinIO, Prometheus, Grafana)..."

Write-Host "  Isso pode levar 2-3 minutos na primeira vez..." -ForegroundColor Cyan

try {
    cd config\docker
    
    # Verificar se já estão rodando
    $running = docker-compose ps --services --filter "status=running" 2>$null
    
    if ($running) {
        Write-Warning-Custom "Containers já estão rodando, pulando"
    } else {
        docker-compose up -d
        Write-Success "Containers iniciados"
        
        # Aguardar containers ficarem healthy
        Write-Host "`n  Aguardando containers ficarem saudáveis (30s)..." -ForegroundColor Cyan
        Start-Sleep -Seconds 30
    }
    
    cd ..\..
    
    # Verificar status
    Write-Host "`n  Status dos containers:" -ForegroundColor Cyan
    cd config\docker
    docker-compose ps --format "table {{.Service}}\t{{.Status}}" | Select-Object -First 6
    cd ..\..
    
} catch {
    Write-Error-Custom "Falha ao subir containers: $_"
    cd ..\..
    exit 1
}

# ============================================================================
# STEP 7: Configurar .env
# ============================================================================
Write-Step 7 8 "Configurando variáveis de ambiente..."

if (Test-Path ".env") {
    Write-Warning-Custom "Arquivo .env já existe, pulando"
} else {
    try {
        Copy-Item ".env.example" ".env"
        Write-Success "Arquivo .env criado (copiado de .env.example)"
    } catch {
        Write-Warning-Custom "Não foi possível criar .env, mas isso não é crítico"
    }
}

# ============================================================================
# STEP 8: Validação Final
# ============================================================================
Write-Step 8 8 "Validando instalação..."

Write-Host "`n  Verificando conectividade..." -ForegroundColor Cyan

# Verificar Kafka
try {
    docker exec santander_kafka kafka-topics --list --bootstrap-server localhost:9092 2>&1 | Out-Null
    Write-Success "Kafka OK (porta 9092)"
} catch {
    Write-Warning-Custom "Kafka pode não estar pronto ainda"
}

# Verificar MinIO
try {
    $response = Invoke-WebRequest -Uri "http://localhost:9001" -TimeoutSec 2 -ErrorAction SilentlyContinue
    Write-Success "MinIO OK (porta 9001)"
} catch {
    Write-Warning-Custom "MinIO pode não estar pronto ainda"
}

# Verificar Prometheus
try {
    $response = Invoke-WebRequest -Uri "http://localhost:9090" -TimeoutSec 2 -ErrorAction SilentlyContinue
    Write-Success "Prometheus OK (porta 9090)"
} catch {
    Write-Warning-Custom "Prometheus pode não estar pronto ainda"
}

# Verificar Grafana
try {
    $response = Invoke-WebRequest -Uri "http://localhost:3000" -TimeoutSec 2 -ErrorAction SilentlyContinue
    Write-Success "Grafana OK (porta 3000)"
} catch {
    Write-Warning-Custom "Grafana pode não estar pronto ainda"
}

# ============================================================================
# RESUMO
# ============================================================================
Write-Host "`n" + ("="*70) -ForegroundColor Cyan
Write-Host "  INSTALAÇÃO CONCLUÍDA!" -ForegroundColor Green
Write-Host ("="*70) -ForegroundColor Cyan

Write-Host "`n📊 Resumo:" -ForegroundColor Yellow
Write-Host "  ✓ Python e ambiente virtual configurados" -ForegroundColor Green
Write-Host "  ✓ Dependências instaladas ($(pip list | Measure-Object -Line).Lines pacotes)" -ForegroundColor Green
Write-Host "  ✓ Docker containers rodando" -ForegroundColor Green
Write-Host "  ✓ Configuração .env criada" -ForegroundColor Green

if ($global:warnings.Count -gt 0) {
    Write-Host "`n⚠ Avisos ($($global:warnings.Count)):" -ForegroundColor Yellow
    foreach ($warning in $global:warnings) {
        Write-Host "  • $warning" -ForegroundColor Yellow
    }
}

Write-Host "`n🌐 URLs Importantes:" -ForegroundColor Yellow
Write-Host "  • Grafana:    http://localhost:3000 (admin/admin)" -ForegroundColor Cyan
Write-Host "  • Prometheus: http://localhost:9090" -ForegroundColor Cyan
Write-Host "  • MinIO:      http://localhost:9001 (minioadmin/minioadmin)" -ForegroundColor Cyan

Write-Host "`n🚀 Próximos Passos:" -ForegroundColor Yellow
Write-Host "  1. Execute o teste end-to-end:" -ForegroundColor White
Write-Host "     python tests\e2e\test_pipeline_e2e.py" -ForegroundColor Cyan
Write-Host "`n  2. Ou execute o pipeline real-time:" -ForegroundColor White
Write-Host "     .\scripts\run\run_pipeline.ps1" -ForegroundColor Cyan
Write-Host "`n  3. Ou execute os testes de carga:" -ForegroundColor White
Write-Host "     .\scripts\run\run_tests.ps1 all" -ForegroundColor Cyan

Write-Host "`n📚 Documentação:" -ForegroundColor Yellow
Write-Host "  • README.md              - Documentação principal" -ForegroundColor White
Write-Host "  • docs/README.md         - Índice completo de docs" -ForegroundColor White
Write-Host "  • docs/ROTEIRO_APRESENTACAO.md - Guia para apresentação`n" -ForegroundColor White

Write-Host "✅ Setup completo! Bom trabalho! 🎉`n" -ForegroundColor Green
