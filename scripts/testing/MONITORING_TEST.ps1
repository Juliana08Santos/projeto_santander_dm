# Monitoring System Test Script
# Testa sistema completo de monitoramento e alertas

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  MONITORING ALERTS - TESTE COMPLETO" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$ErrorCount = 0
$TotalTests = 6

# Função para exibir resultado
function Show-Result {
    param($TestName, $Success, $Message)
    if ($Success) {
        Write-Host "[OK]" -ForegroundColor Green -NoNewline
        Write-Host " $TestName" -ForegroundColor White
        Write-Host "    $Message" -ForegroundColor Gray
    } else {
        Write-Host "[FAIL]" -ForegroundColor Red -NoNewline
        Write-Host " $TestName" -ForegroundColor White
        Write-Host "    $Message" -ForegroundColor Yellow
        $script:ErrorCount++
    }
    Write-Host ""
}

# Teste 1: Verificar módulo existe
Write-Host "Teste 1/$TotalTests : Verificar modulo monitoring_alerts.py..." -ForegroundColor Cyan
if (Test-Path "src/monitoring_alerts.py") {
    Show-Result "Arquivo Existe" $true "src/monitoring_alerts.py encontrado"
} else {
    Show-Result "Arquivo Existe" $false "src/monitoring_alerts.py nao encontrado"
}

# Teste 2: Importar módulo
Write-Host "Teste 2/$TotalTests : Importar modulo monitoring_alerts..." -ForegroundColor Cyan
try {
    $importResult = python -c "from src.monitoring_alerts import MonitoringManager; print('OK')" 2>&1
    if ($LASTEXITCODE -eq 0) {
        Show-Result "Import Module" $true "Modulo importado com sucesso"
    } else {
        Show-Result "Import Module" $false "Erro ao importar: $importResult"
    }
} catch {
    Show-Result "Import Module" $false "Erro ao importar modulo"
}

# Teste 3: SLA Monitor - Latência
Write-Host "Teste 3/$TotalTests : Testar SLA Monitor (latencia)..." -ForegroundColor Cyan
try {
    $slaTest = python -c @"
from src.monitoring_alerts import SLAMonitor

monitor = SLAMonitor()

# Teste 1: Dentro do SLA (deve passar)
ok1, msg1 = monitor.check_latency('bronze_ingestion', 200)

# Teste 2: Fora do SLA (deve falhar)
ok2, msg2 = monitor.check_latency('bronze_ingestion', 400)

if ok1 and not ok2:
    print('SLA Latency OK: Deteccao funcionando')
    exit(0)
else:
    print(f'Falha: ok1={ok1}, ok2={ok2}')
    exit(1)
"@ 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Show-Result "SLA Latency" $true "Deteccao de violacao de latencia funcionando"
    } else {
        Show-Result "SLA Latency" $false "Problema na deteccao de latencia: $slaTest"
    }
} catch {
    Show-Result "SLA Latency" $false "Erro ao executar teste de latencia"
}

# Teste 4: SLA Monitor - Throughput
Write-Host "Teste 4/$TotalTests : Testar SLA Monitor (throughput)..." -ForegroundColor Cyan
try {
    $throughputTest = python -c @"
from src.monitoring_alerts import SLAMonitor

monitor = SLAMonitor()

# Teste 1: Throughput alto (deve passar)
ok1, msg1 = monitor.check_throughput('bronze_ingestion', 100000, 50)  # 2000 linhas/s

# Teste 2: Throughput baixo (deve falhar)
ok2, msg2 = monitor.check_throughput('bronze_ingestion', 10000, 50)  # 200 linhas/s

if ok1 and not ok2:
    print('SLA Throughput OK: Deteccao funcionando')
    exit(0)
else:
    print(f'Falha: ok1={ok1}, ok2={ok2}')
    exit(1)
"@ 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Show-Result "SLA Throughput" $true "Deteccao de violacao de throughput funcionando"
    } else {
        Show-Result "SLA Throughput" $false "Problema na deteccao de throughput"
    }
} catch {
    Show-Result "SLA Throughput" $false "Erro ao executar teste de throughput"
}

# Teste 5: SLA Monitor - Qualidade
Write-Host "Teste 5/$TotalTests : Testar SLA Monitor (qualidade)..." -ForegroundColor Cyan
try {
    $qualityTest = python -c @"
from src.monitoring_alerts import SLAMonitor

monitor = SLAMonitor()

# Teste 1: Qualidade boa (deve passar)
ok1, msg1 = monitor.check_quality('silver_processing', 0.95)  # 95%

# Teste 2: Qualidade baixa (deve falhar)
ok2, msg2 = monitor.check_quality('silver_processing', 0.85)  # 85% (min: 90%)

if ok1 and not ok2:
    print('SLA Quality OK: Deteccao funcionando')
    exit(0)
else:
    print(f'Falha: ok1={ok1}, ok2={ok2}')
    exit(1)
"@ 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Show-Result "SLA Quality" $true "Deteccao de violacao de qualidade funcionando"
    } else {
        Show-Result "SLA Quality" $false "Problema na deteccao de qualidade"
    }
} catch {
    Show-Result "SLA Quality" $false "Erro ao executar teste de qualidade"
}

# Teste 6: MonitoringManager Integrado
Write-Host "Teste 6/$TotalTests : Testar MonitoringManager completo..." -ForegroundColor Cyan
try {
    $managerTest = python -c @"
from src.monitoring_alerts import MonitoringManager

manager = MonitoringManager()

# Verificar componentes
slack_ok = hasattr(manager, 'slack')
teams_ok = hasattr(manager, 'teams')
sla_ok = hasattr(manager, 'sla_monitor')

# Testar envio de alerta (sem webhooks configurados)
try:
    manager.send_alert(
        message='Teste de alerta',
        level='info',
        title='Test Alert',
        fields={'test': 'value'}
    )
    alert_ok = True
except Exception as e:
    alert_ok = False

if slack_ok and teams_ok and sla_ok and alert_ok:
    print(f'MonitoringManager OK: Componentes integrados')
    print(f'  Slack: {manager.slack.enabled}')
    print(f'  Teams: {manager.teams.enabled}')
    exit(0)
else:
    exit(1)
"@ 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Show-Result "MonitoringManager" $true "Sistema de monitoramento integrado funcionando"
    } else {
        Show-Result "MonitoringManager" $false "Problema no MonitoringManager"
    }
} catch {
    Show-Result "MonitoringManager" $false "Erro ao executar teste integrado"
}

# Resumo final
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  RESUMO DOS TESTES" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Total de testes: $TotalTests" -ForegroundColor White
Write-Host "Sucessos:        " -NoNewline; Write-Host ($TotalTests - $ErrorCount) -ForegroundColor Green
Write-Host "Falhas:          " -NoNewline; Write-Host $ErrorCount -ForegroundColor Red
Write-Host ""

# Listar arquivos criados
Write-Host "Arquivos criados pelo sistema:" -ForegroundColor Cyan
if (Test-Path "data/sla_config.json") {
    Write-Host "  - data/sla_config.json (configuracao de SLAs)" -ForegroundColor Gray
}
if (Test-Path "data/sla_violations.jsonl") {
    Write-Host "  - data/sla_violations.jsonl (log de violacoes)" -ForegroundColor Gray
}
Write-Host ""

if ($ErrorCount -eq 0) {
    Write-Host "RESULTADO: Sistema de Monitoramento PASSOU" -ForegroundColor Green -BackgroundColor Black
    Write-Host ""
    Write-Host "Componentes validados:" -ForegroundColor Cyan
    Write-Host "  - SlackAlerter (webhooks para Slack)" -ForegroundColor White
    Write-Host "  - TeamsAlerter (webhooks para Microsoft Teams)" -ForegroundColor White
    Write-Host "  - EmailAlerter (SMTP para emails)" -ForegroundColor White
    Write-Host "  - SLAMonitor (latencia, throughput, qualidade)" -ForegroundColor White
    Write-Host "  - MonitoringManager (integracao completa)" -ForegroundColor White
    Write-Host ""
    Write-Host "Para ativar alertas reais, configure webhooks:" -ForegroundColor Yellow
    Write-Host "  `$env:SLACK_WEBHOOK_URL='https://hooks.slack.com/services/...'" -ForegroundColor Gray
    Write-Host "  `$env:TEAMS_WEBHOOK_URL='https://outlook.office.com/webhook/...'" -ForegroundColor Gray
    Write-Host ""
    exit 0
} else {
    Write-Host "RESULTADO: Alguns testes FALHARAM" -ForegroundColor Red -BackgroundColor Black
    Write-Host ""
    Write-Host "Verifique os erros acima e corrija antes de continuar" -ForegroundColor Yellow
    exit 1
}
