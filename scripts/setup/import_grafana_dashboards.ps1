<#
.SYNOPSIS
    Import Grafana Dashboards via API
    
.DESCRIPTION
    Automatically imports all JSON dashboards from configs/grafana/dashboards/
    into running Grafana instance (localhost:3000)
    
.EXAMPLE
    .\import_grafana_dashboards.ps1
#>

$ErrorActionPreference = "Stop"

# Configuration
$GRAFANA_URL = "http://localhost:3000"
$GRAFANA_USER = "admin"
$GRAFANA_PASS = "admin"
$DASHBOARDS_DIR = "configs/grafana/dashboards"

Write-Host "`n[DESIGN] GRAFANA DASHBOARD IMPORTER" -ForegroundColor Cyan
Write-Host "================================`n" -ForegroundColor Cyan

# Check if Grafana is running
Write-Host "[BUSCA] Checking Grafana connection..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "$GRAFANA_URL/api/health" -Method GET -UseBasicParsing -TimeoutSec 5
    Write-Host "[OK] Grafana is running!" -ForegroundColor Green
} catch {
    Write-Host "[ERRO] ERROR: Grafana is not accessible at $GRAFANA_URL" -ForegroundColor Red
    Write-Host "   Make sure Docker containers are running: docker-compose up -d" -ForegroundColor Yellow
    exit 1
}

# Create authentication header
$base64AuthInfo = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("${GRAFANA_USER}:${GRAFANA_PASS}"))
$headers = @{
    "Authorization" = "Basic $base64AuthInfo"
    "Content-Type" = "application/json"
    "Accept" = "application/json"
}

# Get all JSON files
Write-Host "`n Scanning for dashboard files..." -ForegroundColor Yellow
$dashboardFiles = Get-ChildItem -Path $DASHBOARDS_DIR -Filter "*.json" -ErrorAction Stop

if ($dashboardFiles.Count -eq 0) {
    Write-Host "[ERRO] No dashboard files found in $DASHBOARDS_DIR" -ForegroundColor Red
    exit 1
}

Write-Host "Found $($dashboardFiles.Count) dashboard(s):" -ForegroundColor Green
foreach ($file in $dashboardFiles) {
    Write-Host "  • $($file.Name)" -ForegroundColor White
}

# Import each dashboard
Write-Host "`n Importing dashboards..." -ForegroundColor Yellow
$successCount = 0
$errorCount = 0

foreach ($file in $dashboardFiles) {
    try {
        Write-Host "`n  Processing: $($file.Name)" -ForegroundColor Cyan
        
        # Read dashboard JSON
        $dashboardJson = Get-Content -Path $file.FullName -Raw | ConvertFrom-Json
        
        # Prepare import payload
        $payload = @{
            dashboard = $dashboardJson
            overwrite = $true
            message = "Imported via PowerShell script"
        } | ConvertTo-Json -Depth 50
        
        # Import dashboard
        $response = Invoke-RestMethod -Uri "$GRAFANA_URL/api/dashboards/db" -Method POST -Headers $headers -Body $payload -ContentType "application/json"
        
        Write-Host "  [OK] SUCCESS: $($file.Name)" -ForegroundColor Green
        Write-Host "     Dashboard URL: $GRAFANA_URL$($response.url)" -ForegroundColor Gray
        $successCount++
        
    } catch {
        Write-Host "  [ERRO] ERROR: Failed to import $($file.Name)" -ForegroundColor Red
        Write-Host "     Reason: $($_.Exception.Message)" -ForegroundColor Gray
        $errorCount++
    }
}

# Summary
Write-Host "`n" + "="*50 -ForegroundColor Cyan
Write-Host "[DADOS] IMPORT SUMMARY" -ForegroundColor Cyan
Write-Host "="*50 -ForegroundColor Cyan
Write-Host "Total dashboards: $($dashboardFiles.Count)" -ForegroundColor White
Write-Host "[OK] Imported successfully: $successCount" -ForegroundColor Green
Write-Host "[ERRO] Failed: $errorCount" -ForegroundColor Red

if ($successCount -gt 0) {
    Write-Host "`n[SUCESSO] Dashboards are now available at:" -ForegroundColor Green
    Write-Host "   $GRAFANA_URL/dashboards" -ForegroundColor Cyan
    Write-Host "`n   Login credentials:" -ForegroundColor Yellow
    Write-Host "   Username: $GRAFANA_USER" -ForegroundColor White
    Write-Host "   Password: $GRAFANA_PASS" -ForegroundColor White
}

Write-Host ""
exit 0
