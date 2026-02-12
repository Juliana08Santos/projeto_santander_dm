# 🗂️ Script de Reorganização Automática do Repositório
# Executa a reorganização seguindo boas práticas de estrutura de projeto

Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host "   REORGANIZAÇÃO DO REPOSITÓRIO - SANTANDER DM      " -ForegroundColor Cyan
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host ""

# Verificar se está na raiz do projeto
if (-not (Test-Path "README.md")) {
    Write-Host "❌ ERRO: Execute este script da raiz do projeto!" -ForegroundColor Red
    exit 1
}

Write-Host "📋 Iniciando reorganização..." -ForegroundColor Yellow
Write-Host ""

# Função para criar diretório se não existir
function New-DirectorySafe {
    param($Path)
    if (-not (Test-Path $Path)) {
        New-Item -ItemType Directory -Path $Path -Force | Out-Null
        Write-Host "✅ Criado: $Path" -ForegroundColor Green
    } else {
        Write-Host "⏭️  Já existe: $Path" -ForegroundColor Gray
    }
}

# Função para mover arquivo com segurança
function Move-FileSafe {
    param($Source, $Destination)
    if (Test-Path $Source) {
        Move-Item -Path $Source -Destination $Destination -Force
        Write-Host "✅ Movido: $Source → $Destination" -ForegroundColor Green
    } else {
        Write-Host "⚠️  Não encontrado: $Source" -ForegroundColor Yellow
    }
}

# ==============================================================
# ETAPA 1: CRIAR ESTRUTURA DE PASTAS
# ==============================================================
Write-Host ""
Write-Host "📁 ETAPA 1: Criando estrutura de pastas..." -ForegroundColor Cyan
Write-Host ""

New-DirectorySafe "notebooks"
New-DirectorySafe "tests"
New-DirectorySafe "scripts"
New-DirectorySafe "scripts/setup"
New-DirectorySafe "scripts/kafka"
New-DirectorySafe "scripts/testing"
New-DirectorySafe "scripts/run"
New-DirectorySafe "docs/guias"
New-DirectorySafe "docs/planejamento"
New-DirectorySafe "docs/apresentacao"

# ==============================================================
# ETAPA 2: MOVER NOTEBOOKS
# ==============================================================
Write-Host ""
Write-Host "📓 ETAPA 2: Movendo notebooks..." -ForegroundColor Cyan
Write-Host ""

Move-FileSafe "01_bronze_extracao.ipynb" "notebooks/"
Move-FileSafe "02_silver_limpeza.ipynb" "notebooks/"
Move-FileSafe "03_gold_metricas.ipynb" "notebooks/"
Move-FileSafe "04_analise_visualizacao.ipynb" "notebooks/"

# ==============================================================
# ETAPA 3: MOVER TESTES
# ==============================================================
Write-Host ""
Write-Host "🧪 ETAPA 3: Movendo testes..." -ForegroundColor Cyan
Write-Host ""

Move-FileSafe "test_pipeline.py" "tests/"

# Criar __init__.py em tests
if (-not (Test-Path "tests/__init__.py")) {
    New-Item -ItemType File -Path "tests/__init__.py" -Force | Out-Null
    Write-Host "✅ Criado: tests/__init__.py" -ForegroundColor Green
}

# ==============================================================
# ETAPA 4: MOVER SCRIPTS DE SETUP
# ==============================================================
Write-Host ""
Write-Host "⚙️  ETAPA 4: Movendo scripts de setup..." -ForegroundColor Cyan
Write-Host ""

Move-FileSafe "setup.ps1" "scripts/setup/"
Move-FileSafe "instalar.bat" "scripts/setup/"
Move-FileSafe "INSTALAR_DOCKER.ps1" "scripts/setup/"

# ==============================================================
# ETAPA 5: MOVER SCRIPTS KAFKA
# ==============================================================
Write-Host ""
Write-Host "📡 ETAPA 5: Movendo scripts Kafka..." -ForegroundColor Cyan
Write-Host ""

Move-FileSafe "KAFKA_SETUP.ps1" "scripts/kafka/"
Move-FileSafe "KAFKA_TEST.ps1" "scripts/kafka/"

# ==============================================================
# ETAPA 6: MOVER SCRIPTS DE TESTE
# ==============================================================
Write-Host ""
Write-Host "🔬 ETAPA 6: Movendo scripts de teste..." -ForegroundColor Cyan
Write-Host ""

Move-FileSafe "CI_CD_TEST.ps1" "scripts/testing/"
Move-FileSafe "QUALITY_TEST.ps1" "scripts/testing/"
Move-FileSafe "SECURITY_TEST.ps1" "scripts/testing/"
Move-FileSafe "SCALABILITY_TEST.ps1" "scripts/testing/"
Move-FileSafe "MONITORING_TEST.ps1" "scripts/testing/"

# ==============================================================
# ETAPA 7: MOVER SCRIPTS DE EXECUÇÃO
# ==============================================================
Write-Host ""
Write-Host "▶️  ETAPA 7: Movendo scripts de execução..." -ForegroundColor Cyan
Write-Host ""

Move-FileSafe "INICIAR_TUDO.bat" "scripts/run/"
Move-FileSafe "executar.bat" "scripts/run/"
Move-FileSafe "testar.bat" "scripts/run/"

# ==============================================================
# ETAPA 8: MOVER MONITORAMENTO
# ==============================================================
Write-Host ""
Write-Host "📊 ETAPA 8: Movendo scripts de monitoramento..." -ForegroundColor Cyan
Write-Host ""

Move-FileSafe "MONITORAR_DOCKER.ps1" "scripts/"

# ==============================================================
# ETAPA 9: REORGANIZAR DOCUMENTAÇÃO
# ==============================================================
Write-Host ""
Write-Host "📚 ETAPA 9: Reorganizando documentação..." -ForegroundColor Cyan
Write-Host ""

# Mover documentos de planejamento para docs/planejamento/
Move-FileSafe "PLANO_DATA_EXPERT.md" "docs/planejamento/"
Move-FileSafe "CHECKLIST_DATA_EXPERT.md" "docs/planejamento/"
Move-FileSafe "SCRIPTS.md" "docs/planejamento/"

# Mover documentos de apresentação para docs/apresentacao/
Move-FileSafe "RESUMO_EXECUTIVO.md" "docs/apresentacao/"
Move-FileSafe "CONSIDERACOES_PROJETO.md" "docs/apresentacao/"

# Mover guias para docs/guias/ (se não estiverem lá)
if (Test-Path "docs/CI_CD_GUIA.md") {
    Move-FileSafe "docs/CI_CD_GUIA.md" "docs/guias/"
}
if (Test-Path "docs/DATA_QUALITY_GUIA.md") {
    Move-FileSafe "docs/DATA_QUALITY_GUIA.md" "docs/guias/"
}
if (Test-Path "docs/ESCALABILIDADE_GUIA_BANCA.md") {
    Move-FileSafe "docs/ESCALABILIDADE_GUIA_BANCA.md" "docs/guias/"
}
if (Test-Path "docs/KAFKA_GUIA_BANCA.md") {
    Move-FileSafe "docs/KAFKA_GUIA_BANCA.md" "docs/guias/"
}
if (Test-Path "docs/MONITORING_GUIA.md") {
    Move-FileSafe "docs/MONITORING_GUIA.md" "docs/guias/"
}
if (Test-Path "docs/SECURITY_GUIA.md") {
    Move-FileSafe "docs/SECURITY_GUIA.md" "docs/guias/"
}
if (Test-Path "docs/QUALITY_NOTEBOOK_CELLS.md") {
    Move-FileSafe "docs/QUALITY_NOTEBOOK_CELLS.md" "docs/guias/"
}

# Mover este guia de reorganização para docs/
Move-FileSafe "REORGANIZACAO_REPO.md" "docs/"

# ==============================================================
# ETAPA 10: CRIAR ARQUIVOS DE REFERÊNCIA
# ==============================================================
Write-Host ""
Write-Host "📄 ETAPA 10: Criando arquivos de referência..." -ForegroundColor Cyan
Write-Host ""

# Criar README em cada pasta explicando seu conteúdo
$notebooks_readme = @"
# 📓 Notebooks

Este diretório contém os notebooks Jupyter do pipeline de dados.

## Ordem de Execução:

1. **01_bronze_extracao.ipynb** - Extração de dados brutos (Bronze layer)
2. **02_silver_limpeza.ipynb** - Limpeza e validação (Silver layer)
3. **03_gold_metricas.ipynb** - Agregações e métricas (Gold layer)
4. **04_analise_visualizacao.ipynb** - Análises e visualizações finais

## Como Executar:

```powershell
# Ativar ambiente virtual
.venv\Scripts\Activate.ps1

# Abrir Jupyter
jupyter notebook
```
"@

if (-not (Test-Path "notebooks/README.md")) {
    $notebooks_readme | Out-File -FilePath "notebooks/README.md" -Encoding UTF8
    Write-Host "✅ Criado: notebooks/README.md" -ForegroundColor Green
}

$scripts_readme = @"
# 📜 Scripts

Scripts de automação organizados por função.

## Estrutura:

- **setup/** - Scripts de instalação e configuração inicial
- **kafka/** - Scripts para gerenciar Kafka
- **testing/** - Scripts de teste (quality, security, scalability)
- **run/** - Scripts de execução do pipeline
- **MONITORAR_DOCKER.ps1** - Monitoramento de containers Docker

## Uso Comum:

```powershell
# Setup inicial
.\scripts\setup\setup.ps1

# Iniciar Kafka
.\scripts\kafka\KAFKA_SETUP.ps1

# Executar pipeline completo
.\scripts\run\INICIAR_TUDO.bat

# Rodar testes
.\scripts\testing\QUALITY_TEST.ps1
```
"@

if (-not (Test-Path "scripts/README.md")) {
    $scripts_readme | Out-File -FilePath "scripts/README.md" -Encoding UTF8
    Write-Host "✅ Criado: scripts/README.md" -ForegroundColor Green
}

# ==============================================================
# ETAPA 11: ATUALIZAR .gitignore (se necessário)
# ==============================================================
Write-Host ""
Write-Host "🔒 ETAPA 11: Verificando .gitignore..." -ForegroundColor Cyan
Write-Host ""

$gitignore_content = @"
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
.pytest_cache/
.coverage
coverage.xml
htmlcov/

# Virtual Environment
.venv/
venv/
ENV/
env/

# Jupyter Notebook
.ipynb_checkpoints

# IDEs
.vscode/
.idea/
*.swp
*.swo

# Databricks
.databricks/

# OS
.DS_Store
Thumbs.db

# Data (opcional - comentar se quiser versionar)
# data/bronze/*.parquet
# data/silver/*.parquet
# data/gold/*.parquet

# Logs
*.log
"@

if (-not (Test-Path ".gitignore")) {
    $gitignore_content | Out-File -FilePath ".gitignore" -Encoding UTF8
    Write-Host "✅ Criado: .gitignore" -ForegroundColor Green
} else {
    Write-Host "⏭️  .gitignore já existe (não modificado)" -ForegroundColor Gray
}

# ==============================================================
# ETAPA 12: ATUALIZAR pytest.ini
# ==============================================================
Write-Host ""
Write-Host "🧪 ETAPA 12: Atualizando pytest.ini..." -ForegroundColor Cyan
Write-Host ""

$pytest_content = @"
[pytest]
testpaths = tests
python_files = test_*.py
python_functions = test_*
python_classes = Test*
addopts = 
    --cov=src
    --cov-report=html
    --cov-report=term
    --cov-report=xml
    -v
"@

$pytest_content | Out-File -FilePath "pytest.ini" -Encoding UTF8 -Force
Write-Host "✅ Atualizado: pytest.ini" -ForegroundColor Green

# ==============================================================
# RESUMO FINAL
# ==============================================================
Write-Host ""
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host "   ✅ REORGANIZAÇÃO CONCLUÍDA COM SUCESSO!          " -ForegroundColor Green
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "📊 Estrutura do Repositório:" -ForegroundColor Yellow
Write-Host ""
Write-Host "projeto_santander_dm/" -ForegroundColor White
Write-Host "├── 📓 notebooks/          (4 notebooks)" -ForegroundColor Cyan
Write-Host "├── 🐍 src/                (13 módulos Python)" -ForegroundColor Cyan
Write-Host "├── 🧪 tests/              (testes pytest)" -ForegroundColor Cyan
Write-Host "├── 📜 scripts/           " -ForegroundColor Cyan
Write-Host "│   ├── setup/            (3 scripts)" -ForegroundColor Gray
Write-Host "│   ├── kafka/            (2 scripts)" -ForegroundColor Gray
Write-Host "│   ├── testing/          (5 scripts)" -ForegroundColor Gray
Write-Host "│   └── run/              (3 scripts)" -ForegroundColor Gray
Write-Host "├── 📚 docs/" -ForegroundColor Cyan
Write-Host "│   ├── guias/            (7 guias técnicos)" -ForegroundColor Gray
Write-Host "│   ├── planejamento/     (3 documentos)" -ForegroundColor Gray
Write-Host "│   └── apresentacao/     (2 documentos)" -ForegroundColor Gray
Write-Host "└── 💾 data/               (bronze/silver/gold)" -ForegroundColor Cyan
Write-Host ""

Write-Host "⚠️  PRÓXIMOS PASSOS:" -ForegroundColor Yellow
Write-Host ""
Write-Host "1. Testar se tudo funciona:" -ForegroundColor White
Write-Host "   pytest tests/" -ForegroundColor Gray
Write-Host ""
Write-Host "2. Verificar notebooks:" -ForegroundColor White
Write-Host "   jupyter notebook" -ForegroundColor Gray
Write-Host ""
Write-Host "3. Testar scripts:" -ForegroundColor White
Write-Host "   .\scripts\run\testar.bat" -ForegroundColor Gray
Write-Host ""
Write-Host "4. Commit das mudanças:" -ForegroundColor White
Write-Host "   git add -A" -ForegroundColor Gray
Write-Host "   git commit -m 'refactor: reorganizar estrutura do repositório'" -ForegroundColor Gray
Write-Host ""

Write-Host "✅ Repositório reorganizado com sucesso!" -ForegroundColor Green
Write-Host ""
