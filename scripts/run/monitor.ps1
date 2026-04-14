# Wrapper para monitorar o pipeline
# Uso: .\scripts\run\monitor.ps1

Write-Host "`n╔════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║          MONITOR DE PIPELINE - SANTANDER                  ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════════╝`n" -ForegroundColor Cyan

cd "$PSScriptRoot\..\.."

Write-Host "Iniciando monitor...`n" -ForegroundColor Yellow
python src\monitoring\monitor.py

Write-Host "`n═══════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "Monitor encerrado" -ForegroundColor Green
