# Script completo de teste end-to-end do Kafka

Write-Host "`n=============================================" -ForegroundColor Cyan
Write-Host "  KAFKA END-TO-END TEST - Validacao Completa" -ForegroundColor Cyan
Write-Host "=============================================`n" -ForegroundColor Cyan

$ErrorActionPreference = "Continue"
$testPassCount = 0
$testFailCount = 0

function Test-Step {
    param(
        [string]$Name,
        [scriptblock]$Test
    )
    
    Write-Host "[$Name]" -NoNewline -ForegroundColor Yellow
    try {
        & $Test
        Write-Host " OK" -ForegroundColor Green
        $script:testPassCount++
        return $true
    } catch {
        Write-Host " FALHOU" -ForegroundColor Red
        Write-Host "  Erro: $_" -ForegroundColor Red
        $script:testFailCount++
        return $false
    }
}

# Teste 1: Docker instalado
Test-Step "Docker instalado" {
    $version = docker --version
    if (-not $version) { throw "Docker nao encontrado" }
}

# Teste 2: Docker Compose  instalado
Test-Step "Docker Compose instalado" {
    $version = docker-compose --version
    if (-not $version) { throw "Docker Compose nao encontrado" }
}

# Teste 3: Kafka-python instalado
Test-Step "kafka-python instalado" {
    python -c "import kafka; print(kafka.__version__)"
}

# Teste 4: Iniciar Kafka
Write-Host "`n[Iniciando Kafka...]" -ForegroundColor Yellow
docker-compose up -d

Start-Sleep -Seconds 30

# Teste 5: Kafka rodando
Test-Step "Kafka esta rodando" {
    $status = docker ps --filter "name=santander_kafka" --format "{{.Status}}"
    if ($status -notlike "*Up*") { throw "Kafka nao esta rodando" }
}

# Teste 6: Zookeeper rodando
Test-Step "Zookeeper esta rodando" {
    $status = docker ps --filter "name=santander_zookeeper" --format "{{.Status}}"
    if ($status -notlike "*Up*") { throw "Zookeeper nao esta rodando" }
}

# Teste 7: Kafka UI rodando
Test-Step "Kafka UI esta rodando" {
    $status = docker ps --filter "name=santander_kafka_ui" --format "{{.Status}}"
    if ($status -notlike "*Up*") { throw "Kafka UI nao esta rodando" }
}

# Teste 8: Porta 9092 aberta (Kafka)
Test-Step "Porta 9092 aberta (Kafka)" {
    $test = Test-NetConnection -ComputerName localhost -Port 9092 -WarningAction SilentlyContinue
    if (-not $test.TcpTestSucceeded) { throw "Porta 9092 nao esta aberta" }
}

# Teste 9: Porta 8080 aberta (Kafka UI)
Test-Step "Porta 8080 aberta (Kafka UI)" {
    $test = Test-NetConnection -ComputerName localhost -Port 8080 -WarningAction SilentlyContinue
    if (-not $test.TcpTestSucceeded) { throw "Porta 8080 nao esta aberta" }
}

# Teste 10: Producer funciona
Write-Host "`n[Testando Producer por 20 segundos...]" -ForegroundColor Yellow
$producerJob = Start-Job -ScriptBlock {
    Set-Location $using:PWD
    python src/kafka_producer.py
}

Start-Sleep -Seconds 20
Stop-Job $producerJob
$producerOutput = Receive-Job $producerJob
Remove-Job $producerJob

Test-Step "Producer enviou mensagens" {
    if ($producerOutput -notlike "*Enviado*") { throw "Producer nao enviou mensagens" }
}

# Teste 11: Consumer funciona
Write-Host "`n[Testando Consumer por 20 segundos...]" -ForegroundColor Yellow
$consumerJob = Start-Job -ScriptBlock {
    Set-Location $using:PWD
    python src/kafka_consumer.py
}

Start-Sleep -Seconds 20
Stop-Job $consumerJob
$consumerOutput = Receive-Job $consumerJob
Remove-Job $consumerJob

Test-Step Consumer processou mensagens" {
    if ($consumerOutput -notlike "*processado*") { throw "Consumer nao processou mensagens" }
}

#  12: Dados salvos em Bronze
Test-Step "Dados salvos em Bronze" {
    $files = Get-ChildItem -Path "data/streaming/bronze" -Filter "*.csv" -ErrorAction Stop
    if ($files.Count -eq 0) { throw "Nenhum arquivo em Bronze" }
}

# Teste 13: Dados salvos em Silver
Test-Step "Dados salvos em Silver" {
    $files = Get-ChildItem -Path "data/streaming/silver" -Filter "*.csv" -ErrorAction Stop
    if ($files.Count -eq 0) { throw "Nenhum arquivo em Silver" }
}

# Teste 14: Dados salvos em Gold
Test-Step "Dados salvos em Gold" {
    $files = Get-ChildItem -Path "data/streaming/gold" -Filter "*.csv" -ErrorAction Stop
    if ($files.Count -eq 0) { throw "Nenhum arquivo em Gold" }
}

# Teste 15: Latencia < 30s
Write-Host "`n[Medindo latencia...]" -ForegroundColor Yellow
$latestBronze = Get-ChildItem -Path "data/streaming/bronze" -Filter "*.csv" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$latestGold = Get-ChildItem -Path "data/streaming/gold" -Filter "*.csv" | Sort-Object LastWriteTime -Descending | Select-Object -First 1

if ($latestBronze -and $latestGold) {
    $latency = ($latestGold.LastWriteTime - $latestBronze.LastWriteTime).TotalSeconds
    Test-Step "Latencia < 30s ($latency s)" {
        if ($latency -gt 30) { throw "Latencia muito alta: $latency segundos" }
    }
}

# Resultado Final
Write-Host "`n=============================================" -ForegroundColor Cyan
Write-Host "  RESULTADO DOS TESTES" -ForegroundColor Cyan
Write-Host "=============================================`n" -ForegroundColor Cyan

Write-Host "Passou: $testPassCount testes" -ForegroundColor Green
Write-Host "Falhou: $testFailCount testes" -ForegroundColor $(if ($testFailCount -gt 0) { "Red" } else { "Green" })

if ($testFailCount -eq 0) {
    Write-Host "`n✅ TODOS OS TESTES PASSARAM!" -ForegroundColor Green
    Write-Host "`nProximos passos:" -ForegroundColor Cyan
    Write-Host "1. Acessar Kafka UI: http://localhost:8080"
    Write-Host "2. Ver dados: ls data/streaming/gold/"
    Write-Host "3. Rodar producer: python src/kafka_producer.py"
    Write-Host "4. Rodar consumer: python src/kafka_consumer.py"
} else {
    Write-Host "`n❌ ALGUNS TESTES FALHARAM" -ForegroundColor Red
    Write-Host "`nVerifique os erros acima e tente novamente."
}

Write-Host "`n=============================================" -ForegroundColor Cyan
Write-Host "Para parar Kafka: docker-compose down" -ForegroundColor Yellow
Write-Host "=============================================`n" -ForegroundColor Cyan
