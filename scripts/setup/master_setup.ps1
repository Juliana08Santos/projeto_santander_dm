# Setup Master Script para Windows PowerShell
# =============================================================================
# MASTER SETUP SCRIPT - Academia Santander - Windows Edition
# =============================================================================

$ErrorActionPreference = "Stop"

# Cores
function Write-Step { param($Message) Write-Host "`n━━━━ $Message ━━━━" -ForegroundColor Cyan }
function Write-OK { param($Message) Write-Host "[OK] $Message" -ForegroundColor Green }
function Write-Warn { param($Message) Write-Host "[AVISO]  $Message" -ForegroundColor Yellow }
function Write-Fail { param($Message) Write-Host "[ERRO] $Message" -ForegroundColor Red }

Clear-Host
Write-Host @"
╔══════════════════════════════════════════════════════════════╗
║   [EXECUCAO]  ACADEMIA SANTANDER - ENGENHARIA DE DADOS  [EXECUCAO]           ║
║                                                              ║
║   Setup Automatizado End-to-End (Windows Edition)            ║
╚══════════════════════════════════════════════════════════════╝
"@ -ForegroundColor Cyan

# =============================================================================
# [1] Verificar Prerequisitos
# =============================================================================
Write-Step "[1/12] Verificando prerequisitos"

# Python
if (Get-Command python -ErrorAction SilentlyContinue) {
    $pythonVersion = (python --version 2>&1).ToString().Split()[1]
    Write-OK "Python $pythonVersion instalado"
} else {
    Write-Fail "Python não encontrado. Instale: https://python.org"
    exit 1
}

# Docker
if (Get-Command docker -ErrorAction SilentlyContinue) {
    $dockerVersion = (docker --version).Split()[2].TrimEnd(',')
    Write-OK "Docker $dockerVersion instalado"
    
    # Verificar se Docker está rodando
    try {
        docker ps | Out-Null
        Write-OK "Docker daemon rodando"
    } catch {
        Write-Fail "Docker Desktop não está rodando. Inicie-o primeiro!"
        exit 1
    }
} else {
    Write-Fail "Docker não encontrado. Instale: https://docker.com"
    exit 1
}

# =============================================================================
# [2] Configurar Diretórios
# =============================================================================
Write-Step "[2/12] Configurando diretórios"

$projectRoot = (Get-Location).Path
Write-OK "Diretório do projeto: $projectRoot"

# Criar estrutura
$dirs = @(
    "data\streaming\bronze",
    "data\streaming\silver", 
    "data\streaming\gold",
    "data\quality\reports",
    "data\quality\alerts",
    "data\quality\dashboards",
    "data\quality\history",
    "data\benchmarks",
    "local_data",
    "configs\kafka\secrets",
    "configs\grafana\dashboards",
    "configs\grafana\provisioning",
    "configs\prometheus",
    "scripts\setup",
    "scripts\run",
    "scripts\kafka",
    "scripts\testing",
    "logs"
)

foreach ($dir in $dirs) {
    New-Item -ItemType Directory -Path $dir -Force | Out-Null
}
Write-OK "Estrutura de diretórios criada"

# =============================================================================
# [3] Virtual Environment
# =============================================================================
Write-Step "[3/12] Criando Python Virtual Environment"

if (-not (Test-Path ".venv")) {
    python -m venv .venv
    Write-OK "Virtual environment criado"
} else {
    Write-OK "Virtual environment já existe"
}

# Ativar
& .\.venv\Scripts\Activate.ps1
Write-OK "Virtual environment ativado"

# Upgrade pip
python -m pip install --upgrade pip setuptools wheel --quiet
Write-OK "pip atualizado"

# =============================================================================
# [4] Instalar Dependências
# =============================================================================
Write-Step "[4/12] Instalando dependências Python"

if (Test-Path "requirements.txt") {
    pip install -r requirements.txt --quiet
    $packageCount = (Get-Content requirements.txt | Measure-Object -Line).Lines
    Write-OK "Dependências instaladas ($packageCount pacotes)"
} else {
    Write-Warn "requirements.txt não encontrado, instalando essenciais..."
    pip install kafka-python yfinance pandas sqlalchemy pg8000 minio boto3 prometheus-client python-dotenv --quiet
    Write-OK "Pacotes essenciais instalados"
}

# =============================================================================
# [5] Criar .env
# =============================================================================
Write-Step "[5/12] Configurando variáveis de ambiente"

if (-not (Test-Path ".env")) {
    $envContent = @"
# =============================================================================
# CONFIGURAÇÃO - Academia Santander  
# Gerado automaticamente em $(Get-Date)
# =============================================================================

# ─────────────────────────────────────────────────────────────────────────────
# KAFKA CONFIGURATION
# ─────────────────────────────────────────────────────────────────────────────
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_TOPIC=stock-prices
KAFKA_GROUP_ID=stock-consumer-group
KAFKA_USERNAME=admin
KAFKA_PASSWORD=$(New-Guid | Select-Object -ExpandProperty Guid)

# ─────────────────────────────────────────────────────────────────────────────
# AWS CONFIGURATION
# ─────────────────────────────────────────────────────────────────────────────
AWS_ACCESS_KEY_ID=your-access-key-here
AWS_SECRET_ACCESS_KEY=your-secret-key-here
AWS_S3_BUCKET=santander-data-lake-$(Get-Date -Format 'yyyyMMdd')
AWS_REGION=sa-east-1

# ─────────────────────────────────────────────────────────────────────────────
# MINIO CONFIGURATION
# ─────────────────────────────────────────────────────────────────────────────
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET=cloud

# ─────────────────────────────────────────────────────────────────────────────
# POSTGRESQL + TIMESCALEDB
# ─────────────────────────────────────────────────────────────────────────────
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=santander_stocks
POSTGRES_USER=admin
POSTGRES_PASSWORD=admin123

# ─────────────────────────────────────────────────────────────────────────────
# DATA MASKING (LGPD)
# ─────────────────────────────────────────────────────────────────────────────
MASKING_SALT=$(New-Guid | Select-Object -ExpandProperty Guid)

# ─────────────────────────────────────────────────────────────────────────────
# DATABRICKS
# ─────────────────────────────────────────────────────────────────────────────
DATABRICKS_HOST=https://dbc-cd8c3979-e4b4.cloud.databricks.com
DATABRICKS_TOKEN=your-databricks-token-here

# ─────────────────────────────────────────────────────────────────────────────
# OBSERVABILITY
# ─────────────────────────────────────────────────────────────────────────────
GRAFANA_ADMIN_USER=admin
GRAFANA_ADMIN_PASSWORD=admin
PROMETHEUS_PORT=9090
GRAFANA_PORT=3000

# ─────────────────────────────────────────────────────────────────────────────
# OUTRAS CONFIGURAÇÕES
# ─────────────────────────────────────────────────────────────────────────────
LOG_LEVEL=INFO
PYTHON_ENV=development
"@
    
    Set-Content -Path ".env" -Value $envContent
    Write-OK "Arquivo .env criado"
    Write-Warn "[AVISO]  EDITE o .env com credenciais reais!"
} else {
    Write-OK "Arquivo .env já existe"
}

# =============================================================================
# [6] Limpar Containers Antigos
# =============================================================================
Write-Step "[6/12] Limpando containers antigos"

docker-compose down -v 2>$null
Write-OK "Containers antigos removidos"

# =============================================================================
# [7] Iniciar Serviços Docker
# =============================================================================
Write-Step "[7/12] Iniciando serviços Docker (aguarde ~2 minutos)"

docker-compose up -d
Write-OK "Containers iniciados"

Write-Host "`n[AGUARDE] Aguardando containers ficarem prontos..."
Start-Sleep -Seconds 10

# Verificar status
docker-compose ps

# Aguardar Kafka
Write-Host "`n[AGUARDE] Aguardando Kafka..."
$kafkaReady = $false
for ($i = 1; $i -le 45; $i++) {
    try {
        docker exec kafka kafka-broker-api-versions --bootstrap-server localhost:9092 2>$null | Out-Null
        $kafkaReady = $true
        break
    } catch {
        Start-Sleep -Seconds 2
    }
}
if ($kafkaReady) { Write-OK "Kafka pronto" } else { Write-Warn "Kafka demorou" }

# Aguardar PostgreSQL
Write-Host "`n[AGUARDE] Aguardando PostgreSQL..."
$pgReady = $false
for ($i = 1; $i -le 30; $i++) {
    try {
        docker exec santander_postgres pg_isready -U admin 2>$null | Out-Null
        $pgReady = $true
        break
    } catch {
        Start-Sleep -Seconds 2
    }
}
if ($pgReady) { Write-OK "PostgreSQL pronto" } else { Write-Warn "PostgreSQL demorou" }

# =============================================================================
# [8] Criar Tópicos Kafka
# =============================================================================
Write-Step "[8/12] Criando tópicos Kafka"

# Tópico principal
docker exec kafka kafka-topics --create `
  --bootstrap-server localhost:9092 `
  --topic stock-prices `
  --partitions 10 `
  --replication-factor 1 `
  --if-not-exists `
  --config retention.ms=604800000 2>$null

Write-OK "Tópico 'stock-prices' criado (10 partitions)"

# Tópico DLQ
docker exec kafka kafka-topics --create `
  --bootstrap-server localhost:9092 `
  --topic stock-prices-dlq `
  --partitions 3 `
  --replication-factor 1 `
  --if-not-exists 2>$null

Write-OK "Tópico 'stock-prices-dlq' criado (DLQ)"

# Listar tópicos
Write-Host "`n Tópicos criados:"
docker exec kafka kafka-topics --list --bootstrap-server localhost:9092

# =============================================================================
# [9] Inicializar PostgreSQL
# =============================================================================
Write-Step "[9/12] Inicializando PostgreSQL + TimescaleDB"

if (Test-Path "scripts\setup\init_db.sql") {
    Get-Content "scripts\setup\init_db.sql" | docker exec -i santander_postgres psql -U admin -d santander_stocks 2>$null
    Write-OK "PostgreSQL inicializado"
    
    # Verificar TimescaleDB
    $tsVersion = docker exec santander_postgres psql -U admin -d santander_stocks -t -c "SELECT extversion FROM pg_extension WHERE extname='timescaledb';" 2>$null
    if ($tsVersion) {
        Write-OK "TimescaleDB $($tsVersion.Trim()) instalado"
    }
} else {
    Write-Warn "init_db.sql não encontrado"
}

# =============================================================================
# [10] Testar Conexões
# =============================================================================
Write-Step "[10/12] Testando conexões"

# Kafka
try {
    docker exec kafka kafka-broker-api-versions --bootstrap-server localhost:9092 2>$null | Out-Null
    Write-OK "Kafka: Conexão OK"
} catch {
    Write-Fail "Kafka: Falha"
}

# PostgreSQL
try {
    docker exec santander_postgres psql -U admin -d santander_stocks -c 'SELECT 1' 2>$null | Out-Null
    Write-OK "PostgreSQL: Conexão OK"
} catch {
    Write-Fail "PostgreSQL: Falha"
}

# MinIO
try {
    Invoke-WebRequest -Uri "http://localhost:9000/minio/health/live" -UseBasicParsing -TimeoutSec 5 | Out-Null
    Write-OK "MinIO: Conexão OK"
} catch {
    Write-Warn "MinIO: Pode estar iniciando"
}

# =============================================================================
# [11] Criar Scripts de Execução
# =============================================================================
Write-Step "[11/12] Criando scripts de execução"

# Producer
$producerScript = @'
& .\.venv\Scripts\Activate.ps1
$env:PYTHONPATH = (Get-Location).Path
Write-Host "[EXECUCAO] Iniciando Kafka Producer..."
python src\kafka_producer.py
'@
Set-Content -Path "scripts\run\start_producer.ps1" -Value $producerScript

# Consumer
$consumerScript = @'
& .\.venv\Scripts\Activate.ps1
$env:PYTHONPATH = (Get-Location).Path
Write-Host "[EXECUCAO] Iniciando Kafka Consumer..."
python src\kafka_consumer.py
'@
Set-Content -Path "scripts\run\start_consumer.ps1" -Value $consumerScript

# Testes
$testScript = @'
& .\.venv\Scripts\Activate.ps1
$env:PYTHONPATH = (Get-Location).Path
Write-Host "[TESTE] Executando testes..."
pytest tests\ -v --tb=short
'@
Set-Content -Path "scripts\run\run_tests.ps1" -Value $testScript

Write-OK "Scripts criados em scripts\run\"

# =============================================================================
# [12] Finalizar
# =============================================================================
Write-Step "[12/12] Setup completo! [SUCESSO]"

Write-Host @"

╔══════════════════════════════════════════════════════════════════╗
║                    [OK]  SETUP CONCLUÍDO  [OK]                        ║
╚══════════════════════════════════════════════════════════════════╝

[DADOS] Status dos Serviços:
"@ -ForegroundColor Green

docker-compose ps --format "table {{.Name}}`t{{.Status}}`t{{.Ports}}"

Write-Host @"

[REDE] URLs dos Serviços:
  • Kafka UI:       http://localhost:8080
  • MinIO Console:  http://localhost:9001  (minioadmin/minioadmin)
  • Grafana:        http://localhost:3000  (admin/admin)
  • Prometheus:     http://localhost:9090

[EXECUCAO] Como Executar:
  1. Producer:  .\scripts\run\start_producer.ps1
  2. Consumer:  .\scripts\run\start_consumer.ps1
  3. Testes:    .\scripts\run\run_tests.ps1

[NOTA] Próximos Passos:
  [ ] 1. Edite .env com credenciais AWS
  [ ] 2. Configure Databricks
  [ ] 3. Teste producer/consumer
  [ ] 4. Configure dashboards Grafana

 Documentação:
  • docs\PLANO_COMPLETO_S3_DATABRICKS.md
  • docs\DATABRICKS_RESUMO_EXECUTIVO.md
  • consideracoes.md

"@ -ForegroundColor Cyan

Write-Warn "[AVISO]  Lembre-se de editar o arquivo .env com credenciais reais!"

Write-Host "`n Pronto para começar! Boa sorte! `n" -ForegroundColor Green
