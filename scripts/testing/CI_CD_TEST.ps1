# CI/CD Local Test Script
# Simula o pipeline do GitHub Actions localmente

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  CI/CD PIPELINE - TESTE LOCAL" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$ErrorCount = 0
$WarningCount = 0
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

# Teste 1: Python instalado
Write-Host "Teste 1/$TotalTests : Verificar Python..." -ForegroundColor Cyan
try {
    $pythonVersion = python --version 2>&1
    Show-Result "Python Version" $true $pythonVersion
} catch {
    Show-Result "Python Version" $false "Python nao encontrado"
}

# Teste 2: Dependências principais
Write-Host "Teste 2/$TotalTests : Verificar dependencias principais..." -ForegroundColor Cyan
$requiredPackages = @("pandas", "numpy", "pytest", "flake8", "black")
$missingPackages = @()

foreach ($package in $requiredPackages) {
    $result = python -c "import $package" 2>&1
    if ($LASTEXITCODE -ne 0) {
        $missingPackages += $package
    }
}

if ($missingPackages.Count -eq 0) {
    Show-Result "Dependencias" $true "Todos os pacotes necessarios instalados"
} else {
    Show-Result "Dependencias" $false "Faltam pacotes: $($missingPackages -join ', ')"
    Write-Host "    Instale com: pip install $($missingPackages -join ' ')" -ForegroundColor Yellow
}

# Teste 3: Linting com Flake8
Write-Host "Teste 3/$TotalTests : Executar linting (Flake8)..." -ForegroundColor Cyan
try {
    $flake8Output = flake8 src/ --count 2>&1
    $flake8Errors = ($flake8Output | Select-String "E9|F63|F7|F82").Count
    
    if ($flake8Errors -eq 0) {
        Show-Result "Flake8 Linting" $true "Nenhum erro critico encontrado"
    } else {
        Show-Result "Flake8 Linting" $false "$flake8Errors erros criticos encontrados"
    }
} catch {
    Show-Result "Flake8 Linting" $false "Flake8 nao instalado (pip install flake8)"
}

# Teste 4: Formatação com Black (verificação)
Write-Host "Teste 4/$TotalTests : Verificar formatacao (Black)..." -ForegroundColor Cyan
try {
    $blackCheck = black --check src/ 2>&1
    if ($LASTEXITCODE -eq 0) {
        Show-Result "Black Format" $true "Codigo formatado corretamente"
    } else {
        Show-Result "Black Format" $false "Codigo precisa formatacao (black src/)"
        $script:WarningCount++
    }
} catch {
    Show-Result "Black Format" $false "Black nao instalado (pip install black)"
}

# Teste 5: Testes unitários
Write-Host "Teste 5/$TotalTests : Executar testes unitarios..." -ForegroundColor Cyan
if (Test-Path "test_pipeline.py") {
    try {
        $pytestOutput = pytest test_pipeline.py -v --tb=short 2>&1 | Out-String
        
        if ($LASTEXITCODE -eq 0) {
            $passedTests = ($pytestOutput | Select-String "passed").Matches.Count
            Show-Result "Unit Tests" $true "$passedTests testes passaram"
        } else {
            Show-Result "Unit Tests" $false "Alguns testes falharam"
        }
    } catch {
        Show-Result "Unit Tests" $false "Pytest nao instalado (pip install pytest)"
    }
} else {
    Show-Result "Unit Tests" $false "Arquivo test_pipeline.py nao encontrado"
}

# Teste 6: Validação de qualidade de dados
Write-Host "Teste 6/$TotalTests : Validar qualidade de dados..." -ForegroundColor Cyan
if (Test-Path "src/data_quality.py") {
    try {
        $qualityTest = python -c @"
import pandas as pd
import numpy as np
from datetime import datetime
from src.data_quality import DataQualityChecker

df = pd.DataFrame({
    'ticker': np.random.choice(['PETR4', 'VALE3'], 100),
    'data': pd.date_range(end=datetime.now(), periods=100, freq='1min'),
    'preco_abertura': np.random.uniform(20, 100, 100)
})

checker = DataQualityChecker(layer='test')
results = checker.run_all_validations(df, required_columns=['ticker'], unique_columns=[], range_checks={}, max_age_hours=24)
score = checker.calculate_quality_score(results)
print(f'Score: {score:.1f}%')
exit(0 if score >= 90 else 1)
"@ 2>&1
        
        if ($LASTEXITCODE -eq 0) {
            $scoreMatch = $qualityTest | Select-String "Score: ([\d.]+)%"
            if ($scoreMatch) {
                $score = $scoreMatch.Matches.Groups[1].Value
                Show-Result "Data Quality" $true "Score de qualidade: $score%"
            } else {
                Show-Result "Data Quality" $true "Validacoes executadas com sucesso"
            }
        } else {
            Show-Result "Data Quality" $false "Score abaixo de 90% ou erro na execucao"
        }
    } catch {
        Show-Result "Data Quality" $false "Erro ao executar validacoes: $_"
    }
} else {
    Show-Result "Data Quality" $false "Arquivo src/data_quality.py nao encontrado"
}

# Resumo final
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  RESUMO DO PIPELINE" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Total de testes: $TotalTests" -ForegroundColor White
Write-Host "Sucessos:        " -NoNewline; Write-Host ($TotalTests - $ErrorCount) -ForegroundColor Green
Write-Host "Falhas:          " -NoNewline; Write-Host $ErrorCount -ForegroundColor Red
Write-Host "Warnings:        " -NoNewline; Write-Host $WarningCount -ForegroundColor Yellow
Write-Host ""

if ($ErrorCount -eq 0) {
    Write-Host "RESULTADO: Pipeline PASSOU" -ForegroundColor Green -BackgroundColor Black
    Write-Host ""
    Write-Host "Proximo passo:" -ForegroundColor Cyan
    Write-Host "  git add ." -ForegroundColor White
    Write-Host "  git commit -m 'CI/CD pipeline implementado'" -ForegroundColor White
    Write-Host "  git push origin main" -ForegroundColor White
    Write-Host ""
    Write-Host "O pipeline sera executado automaticamente no GitHub Actions" -ForegroundColor Gray
    exit 0
} else {
    Write-Host "RESULTADO: Pipeline FALHOU" -ForegroundColor Red -BackgroundColor Black
    Write-Host ""
    Write-Host "Corrija os erros acima antes de fazer commit" -ForegroundColor Yellow
    Write-Host ""
    
    # Sugestões de correção
    if ($missingPackages.Count -gt 0) {
        Write-Host "Instalar dependencias faltantes:" -ForegroundColor Cyan
        Write-Host "  pip install -r requirements.txt" -ForegroundColor White
        Write-Host "  pip install pytest black flake8 pylint" -ForegroundColor White
    }
    
    exit 1
}
