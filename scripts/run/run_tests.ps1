# Wrapper para executar Testes de Carga
# Uso: .\scripts\run\run_tests.ps1 [test_name]
# Exemplos:
#   .\scripts\run\run_tests.ps1 100k
#   .\scripts\run\run_tests.ps1 carga
#   .\scripts\run\run_tests.ps1 stress
#   .\scripts\run\run_tests.ps1 all

param(
    [string]$TestName = "all"
)

Write-Host "`n╔════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║          TESTES DE CARGA - SANTANDER                      ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════════╝`n" -ForegroundColor Cyan

cd "$PSScriptRoot\..\.."

switch ($TestName.ToLower()) {
    "100k" {
        Write-Host "Executando: Teste 100k registros`n" -ForegroundColor Yellow
        python tests\load\test_100k.py
    }
    "carga" {
        Write-Host "Executando: Teste de carga real`n" -ForegroundColor Yellow
        python tests\load\test_carga_real.py
    }
    "stress" {
        Write-Host "Executando: Teste de stress extremo`n" -ForegroundColor Yellow
        python tests\load\test_stress_extremo.py
    }
    "all" {
        Write-Host "Executando: TODOS os testes de carga`n" -ForegroundColor Yellow
        Write-Host "═══════════════════════════════════════════════════════════" -ForegroundColor Cyan
        Write-Host "TESTE 1/3: 100k registros" -ForegroundColor Magenta
        Write-Host "═══════════════════════════════════════════════════════════`n" -ForegroundColor Cyan
        python tests\load\test_100k.py
        
        Write-Host "`n═══════════════════════════════════════════════════════════" -ForegroundColor Cyan
        Write-Host "TESTE 2/3: Carga real" -ForegroundColor Magenta
        Write-Host "═══════════════════════════════════════════════════════════`n" -ForegroundColor Cyan
        python tests\load\test_carga_real.py
        
        Write-Host "`n═══════════════════════════════════════════════════════════" -ForegroundColor Cyan
        Write-Host "TESTE 3/3: Stress extremo" -ForegroundColor Magenta
        Write-Host "═══════════════════════════════════════════════════════════`n" -ForegroundColor Cyan
        python tests\load\test_stress_extremo.py
    }
    default {
        Write-Host "[ERRO] Teste desconhecido: $TestName" -ForegroundColor Red
        Write-Host "`nTestes disponíveis:" -ForegroundColor Yellow
        Write-Host "  .\scripts\run\run_tests.ps1 100k     - Teste 100k registros" -ForegroundColor White
        Write-Host "  .\scripts\run\run_tests.ps1 carga    - Teste carga real" -ForegroundColor White
        Write-Host "  .\scripts\run\run_tests.ps1 stress   - Teste stress extremo" -ForegroundColor White
        Write-Host "  .\scripts\run\run_tests.ps1 all      - Todos os testes`n" -ForegroundColor White
        exit 1
    }
}

Write-Host "`n═══════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "Testes concluídos!" -ForegroundColor Green
