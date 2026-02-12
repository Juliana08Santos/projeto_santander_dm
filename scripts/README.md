# 📜 Scripts de Automação

Scripts organizados por função para facilitar manutenção e execução.

## 📁 Estrutura

### `setup/` - Instalação e Configuração
- **setup.ps1** - Configuração inicial do ambiente
- **instalar.bat** - Instalação de dependências (Windows)
- **INSTALAR_DOCKER.ps1** - Instalação do Docker Desktop

### `kafka/` - Apache Kafka
- **KAFKA_SETUP.ps1** - Inicia stack Kafka (Zookeeper + Broker + UI)
- **KAFKA_TEST.ps1** - Testa conexão e funcionamento do Kafka

### `testing/` - Testes Automatizados
- **CI_CD_TEST.ps1** - Simula pipeline CI/CD localmente
- **QUALITY_TEST.ps1** - Testes de qualidade de dados
- **SECURITY_TEST.ps1** - Testes de segurança e compliance
- **SCALABILITY_TEST.ps1** - Benchmark de escalabilidade
- **MONITORING_TEST.ps1** - Testes de observabilidade

### `run/` - Execução do Pipeline
- **INICIAR_TUDO.bat** - Executa pipeline completo (Bronze→Silver→Gold)
- **executar.bat** - Execução customizada
- **testar.bat** - Testes rápidos

### Raiz `scripts/`
- **MONITORAR_DOCKER.ps1** - Monitora containers Docker em tempo real

## 🚀 Uso Comum

### Setup Inicial
```powershell
# 1. Instalar dependências
.\scripts\setup\instalar.bat

# 2. Configurar ambiente
.\scripts\setup\setup.ps1

# 3. Instalar Docker (se necessário)
.\scripts\setup\INSTALAR_DOCKER.ps1
```

### Kafka
```powershell
# Iniciar Kafka
.\scripts\kafka\KAFKA_SETUP.ps1

# Testar Kafka
.\scripts\kafka\KAFKA_TEST.ps1

# Monitorar: http://localhost:8080
```

### Pipeline
```powershell
# Executar pipeline completo
.\scripts\run\INICIAR_TUDO.bat

# Testar rapidamente
.\scripts\run\testar.bat
```

### Testes
```powershell
# Rodar todos os testes
.\scripts\testing\CI_CD_TEST.ps1

# Teste específico
.\scripts\testing\QUALITY_TEST.ps1
```

## 📊 Monitoramento
```powershell
# Monitorar Docker
.\scripts\MONITORAR_DOCKER.ps1
```
