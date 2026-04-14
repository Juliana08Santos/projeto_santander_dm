#!/bin/bash
# ╔════════════════════════════════════════════════════════════╗
# ║     SETUP AUTOMATIZADO - PROJETO SANTANDER                 ║
# ║     Instalação completa em 5 minutos (Linux/Mac)          ║
# ╚════════════════════════════════════════════════════════════╝
#
# Uso: chmod +x setup.sh && ./setup.sh
#
# Tempo estimado: 5-7 minutos

set -e

CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${CYAN}"
echo "╔════════════════════════════════════════════════════════════╗"
echo "║     SETUP SANTANDER DATA PIPELINE                          ║"
echo "║     Instalação Automatizada (Linux/Mac)                    ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

ERRORS=()
WARNINGS=()

write_step() {
    echo -e "\n${YELLOW}[$1/$2] $3${NC}"
}

write_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

write_error() {
    echo -e "${RED}✗ $1${NC}"
    ERRORS+=("$1")
}

write_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
    WARNINGS+=("$1")
}

# ============================================================================
# STEP 1: Verificar Python
# ============================================================================
write_step 1 8 "Verificando Python..."

if ! command -v python3 &> /dev/null; then
    write_error "Python3 não encontrado"
    echo -e "\n  Instale Python 3.9+:"
    echo "    Ubuntu/Debian: sudo apt install python3 python3-pip python3-venv"
    echo "    Mac: brew install python@3.11"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d'.' -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d'.' -f2)

if [ "$PYTHON_MAJOR" -ge 3 ] && [ "$PYTHON_MINOR" -ge 9 ]; then
    write_success "Python $PYTHON_VERSION encontrado"
else
    write_error "Python 3.9+ é necessário. Encontrado: $PYTHON_VERSION"
    exit 1
fi

# ============================================================================
# STEP 2: Criar Ambiente Virtual
# ============================================================================
write_step 2 8 "Criando ambiente virtual..."

if [ -d ".venv" ]; then
    write_warning "Ambiente virtual já existe, pulando criação"
else
    python3 -m venv .venv
    write_success "Ambiente virtual criado: .venv/"
fi

# ============================================================================
# STEP 3: Ativar Ambiente Virtual e Instalar Dependências
# ============================================================================
write_step 3 8 "Ativando ambiente e instalando dependências..."

source .venv/bin/activate
echo "  Isso pode levar 2-3 minutos..."

python -m pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
write_success "Todas dependências instaladas"

# ============================================================================
# STEP 4: Verificar Docker
# ============================================================================
write_step 4 8 "Verificando Docker..."

if ! command -v docker &> /dev/null; then
    write_error "Docker não encontrado"
    echo -e "\n  Instale Docker:"
    echo "    Ubuntu: https://docs.docker.com/engine/install/ubuntu/"
    echo "    Mac: https://docs.docker.com/desktop/install/mac-install/"
    exit 1
fi

write_success "Docker encontrado"

if ! docker ps &> /dev/null; then
    write_error "Docker não está rodando"
    echo -e "\n  Inicie o Docker e execute o setup novamente"
    exit 1
fi

write_success "Docker está rodando"

# ============================================================================
# STEP 5: Verificar Docker Compose
# ============================================================================
write_step 5 8 "Verificando Docker Compose..."

if ! command -v docker-compose &> /dev/null; then
    write_error "Docker Compose não encontrado"
    echo -e "\n  Instale Docker Compose:"
    echo "    https://docs.docker.com/compose/install/"
    exit 1
fi

write_success "Docker Compose encontrado"

# ============================================================================
# STEP 6: Subir Containers
# ============================================================================
write_step 6 8 "Subindo containers (Kafka, MinIO, Prometheus, Grafana)..."

echo "  Isso pode levar 2-3 minutos na primeira vez..."

cd config/docker

RUNNING=$(docker-compose ps --services --filter "status=running" 2>/dev/null || echo "")

if [ -n "$RUNNING" ]; then
    write_warning "Containers já estão rodando, pulando"
else
    docker-compose up -d
    write_success "Containers iniciados"
    
    echo -e "\n  Aguardando containers ficarem saudáveis (30s)..."
    sleep 30
fi

cd ../..

echo -e "\n  Status dos containers:"
cd config/docker
docker-compose ps
cd ../..

# ============================================================================
# STEP 7: Configurar .env
# ============================================================================
write_step 7 8 "Configurando variáveis de ambiente..."

if [ -f ".env" ]; then
    write_warning "Arquivo .env já existe, pulando"
else
    cp .env.example .env
    write_success "Arquivo .env criado"
fi

# ============================================================================
# STEP 8: Validação Final
# ============================================================================
write_step 8 8 "Validando instalação..."

echo -e "\n  Verificando conectividade..."

# Verificar Kafka
if docker exec santander_kafka kafka-topics --list --bootstrap-server localhost:9092 &> /dev/null; then
    write_success "Kafka OK (porta 9092)"
else
    write_warning "Kafka pode não estar pronto ainda"
fi

# Verificar MinIO
if curl -s -o /dev/null -w "%{http_code}" http://localhost:9001 | grep -q "200\|403"; then
    write_success "MinIO OK (porta 9001)"
else
    write_warning "MinIO pode não estar pronto ainda"
fi

# Verificar Prometheus
if curl -s -o /dev/null -w "%{http_code}" http://localhost:9090 | grep -q "200"; then
    write_success "Prometheus OK (porta 9090)"
else
    write_warning "Prometheus pode não estar pronto ainda"
fi

# Verificar Grafana
if curl -s -o /dev/null -w "%{http_code}" http://localhost:3000 | grep -q "200\|302"; then
    write_success "Grafana OK (porta 3000)"
else
    write_warning "Grafana pode não estar pronto ainda"
fi

# ============================================================================
# RESUMO
# ============================================================================
echo -e "\n${CYAN}======================================================================"
echo "  INSTALAÇÃO CONCLUÍDA!"
echo "======================================================================${NC}"

echo -e "\n${YELLOW}📊 Resumo:${NC}"
echo -e "${GREEN}  ✓ Python e ambiente virtual configurados${NC}"
echo -e "${GREEN}  ✓ Dependências instaladas ($(pip list | wc -l) pacotes)${NC}"
echo -e "${GREEN}  ✓ Docker containers rodando${NC}"
echo -e "${GREEN}  ✓ Configuração .env criada${NC}"

if [ ${#WARNINGS[@]} -gt 0 ]; then
    echo -e "\n${YELLOW}⚠ Avisos (${#WARNINGS[@]}):${NC}"
    for warning in "${WARNINGS[@]}"; do
        echo -e "${YELLOW}  • $warning${NC}"
    done
fi

echo -e "\n${YELLOW}🌐 URLs Importantes:${NC}"
echo -e "${CYAN}  • Grafana:    http://localhost:3000 (admin/admin)${NC}"
echo -e "${CYAN}  • Prometheus: http://localhost:9090${NC}"
echo -e "${CYAN}  • MinIO:      http://localhost:9001 (minioadmin/minioadmin)${NC}"

echo -e "\n${YELLOW}🚀 Próximos Passos:${NC}"
echo -e "  1. Ative o ambiente virtual:"
echo -e "${CYAN}     source .venv/bin/activate${NC}"
echo -e "\n  2. Execute o teste end-to-end:"
echo -e "${CYAN}     python tests/e2e/test_pipeline_e2e.py${NC}"
echo -e "\n  3. Ou execute o pipeline real-time:"
echo -e "${CYAN}     python src/pipeline/realtime.py${NC}"

echo -e "\n${YELLOW}📚 Documentação:${NC}"
echo "  • README.md              - Documentação principal"
echo "  • docs/README.md         - Índice completo de docs"
echo "  • docs/ROTEIRO_APRESENTACAO.md - Guia para apresentação"

echo -e "\n${GREEN}✅ Setup completo! Bom trabalho! 🎉${NC}\n"
