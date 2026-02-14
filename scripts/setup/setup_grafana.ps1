#!/usr/bin/env pwsh
# Configurar Grafana Dashboards automaticamente

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  SETUP GRAFANA DASHBOARDS" -ForegroundColor Yellow
Write-Host "========================================`n" -ForegroundColor Cyan

$GRAFANA_URL = "http://localhost:3000"
$GRAFANA_USER = "admin"
$GRAFANA_PASS = "admin"

# Credenciais Base64
$auth = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("$($GRAFANA_USER):$($GRAFANA_PASS)"))
$headers = @{
    "Authorization" = "Basic $auth"
    "Content-Type" = "application/json"
}

Write-Host "[1/4] Verificando Grafana..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "$GRAFANA_URL/api/health" -Method GET -ErrorAction Stop
    Write-Host "  [OK] Grafana online`n" -ForegroundColor Green
} catch {
    Write-Host "  [ERRO] Grafana offline. Execute: docker-compose up -d`n" -ForegroundColor Red
    exit 1
}

Write-Host "[2/4] Configurando datasource Prometheus..." -ForegroundColor Yellow
$datasource = @{
    name = "Prometheus"
    type = "prometheus"
    url = "http://prometheus:9090"
    access = "proxy"
    isDefault = $true
} | ConvertTo-Json

try {
    Invoke-RestMethod -Uri "$GRAFANA_URL/api/datasources" -Method POST -Headers $headers -Body $datasource -ErrorAction SilentlyContinue | Out-Null
    Write-Host "  [OK] Prometheus datasource configurado`n" -ForegroundColor Green
} catch {
    Write-Host "  [INFO] Datasource ja existe`n" -ForegroundColor Gray
}

Write-Host "[3/4] Importando dashboards..." -ForegroundColor Yellow
$dashboards_json = Get-Content "grafana_dashboards.json" | ConvertFrom-Json

$imported = 0
foreach ($dash in $dashboards_json.dashboards) {
    $import_body = @{
        dashboard = $dash.dashboard
        overwrite = $true
    } | ConvertTo-Json -Depth 10
    
    try {
        $result = Invoke-RestMethod -Uri "$GRAFANA_URL/api/dashboards/db" -Method POST -Headers $headers -Body $import_body
        $dash_title = $dash.dashboard.title
        Write-Host "  [OK] $dash_title" -ForegroundColor Gray
        $imported++
    } catch {
        Write-Host "  [ERRO] Falha ao importar dashboard" -ForegroundColor Red
    }
}

Write-Host "`n[4/4] Configurando alerts..." -ForegroundColor Yellow

$alert_channels = @(
    @{
        name = "High Lag Alert"
        type = "email"
        isDefault = $false
        sendReminder = $true
        frequency = "5m"
        settings = @{
            addresses = "alert@empresa.com"
        }
    }
)

foreach ($channel in $alert_channels) {
    $channel_json = $channel | ConvertTo-Json
    try {
        Invoke-RestMethod -Uri "$GRAFANA_URL/api/alert-notifications" -Method POST -Headers $headers -Body $channel_json -ErrorAction SilentlyContinue | Out-Null
        Write-Host "  [OK] Alert channel: $($channel.name)" -ForegroundColor Gray
    } catch {
        Write-Host "  [INFO] Alert channel ja existe" -ForegroundColor Gray
    }
}

Write-Host "`n========================================" -ForegroundColor Green
Write-Host "  GRAFANA CONFIGURADO!" -ForegroundColor Green
Write-Host "========================================`n" -ForegroundColor Green

Write-Host "Dashboards importados: $imported" -ForegroundColor White
Write-Host "`nAcesse: $GRAFANA_URL" -ForegroundColor Cyan
Write-Host "User: admin / Pass: admin`n" -ForegroundColor Gray

Write-Host "Dashboards disponiveis:" -ForegroundColor Yellow
Write-Host "  1. Kafka Health Monitor" -ForegroundColor Gray
Write-Host "  2. Data Pipeline Quality" -ForegroundColor Gray
Write-Host "  3. Business Metrics - Stock Market`n" -ForegroundColor Gray

Write-Host "========================================`n" -ForegroundColor Cyan
