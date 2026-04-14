# Wrapper para executar o Pipeline Real-Time
# Uso: .\scripts\run\run_pipeline.ps1

# ===== CONSTANTES =====
$EXIT_SUCCESS = 0
$EXIT_ERROR = 1
$DOCKER_DIR = "$PSScriptRoot\..\..\config\docker"
$PROJECT_ROOT = "$PSScriptRoot\..\.."
$VENV_PATH = ".venv\Scripts\Activate.ps1"
$PIPELINE_SCRIPT = "src\pipeline\realtime.py"

# ===== FUNCOES =====
function Show-Header {
    Write-Host "`n╔════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
    Write-Host "║          PIPELINE SANTANDER - EXECUÇÃO                    ║" -ForegroundColor Cyan  
    Write-Host "╚════════════════════════════════════════════════════════════╝`n" -ForegroundColor Cyan
}

function Test-DockerRunning {
    Write-Host "[1/3] Verificando Docker..." -ForegroundColor Yellow
    Push-Location $DOCKER_DIR
    
    try {
        docker-compose ps -q | Out-Null
        if ($LASTEXITCODE -ne $EXIT_SUCCESS) {
            throw "Docker Compose nao esta rodando"
        }
        Write-Host "[OK] Docker esta ativo" -ForegroundColor Green
        return $true
    }
    catch {
        Write-Host "`n[ERRO] Docker nao esta rodando!" -ForegroundColor Red
        Write-Host "  Execute: cd config/docker; docker-compose up -d`n" -ForegroundColor Yellow
        return $false
    }
    finally {
        Pop-Location
    }
}

function Test-PythonEnvironment {
    Write-Host "`n[2/3] Verificando ambiente Python..." -ForegroundColor Yellow
    
    if (Test-Path $VENV_PATH) {
        Write-Host "[OK] Ambiente virtual encontrado" -ForegroundColor Green
        return $true
    }
    else {
        Write-Host "[AVISO] Ambiente virtual nao encontrado" -ForegroundColor Yellow
        return $true  # Nao bloqueia execucao
    }
}

function Start-Pipeline {
    Write-Host "`n[3/3] Iniciando Pipeline Real-Time..." -ForegroundColor Yellow
    Write-Host "═══════════════════════════════════════════════════════════`n" -ForegroundColor Cyan
    
    python $PIPELINE_SCRIPT
    $exitCode = $LASTEXITCODE
    
    Write-Host "`n═══════════════════════════════════════════════════════════" -ForegroundColor Cyan
    if ($exitCode -eq $EXIT_SUCCESS) {
        Write-Host "[OK] Pipeline concluido com sucesso" -ForegroundColor Green
    }
    else {
        Write-Host "[ERRO] Pipeline falhou com codigo: $exitCode" -ForegroundColor Red
    }
    
    return $exitCode
}

# ===== EXECUCAO PRINCIPAL =====
Show-Header

if (-not (Test-DockerRunning)) {
    exit $EXIT_ERROR
}

Test-PythonEnvironment | Out-Null

$result = Start-Pipeline
exit $result
