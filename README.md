# Pipeline de Engenharia de Dados - Mercado de Ações B3

Sistema completo de extração, processamento e análise de dados do mercado de ações brasileiro.

## Arquitetura

O projeto implementa uma arquitetura Lambda com três camadas:

- **Batch Layer**: Processamento batch em PostgreSQL/TimescaleDB com materialização de views
- **Speed Layer**: Streaming em tempo real via Kafka + Redis para métricas instantâneas  
- **Serving Layer**: Camada unificada que combina dados históricos e tempo real

### Camadas Medallion

**Bronze**: Dados brutos ingeridos do Kafka, armazenados em Parquet no MinIO  
**Silver**: Dados limpos e validados, com transformações aplicadas  
**Gold**: Métricas agregadas e datasets prontos para análise

## Componentes

### Infraestrutura
- Apache Kafka: Streaming de cotações em tempo real
- MinIO: Data lake distribuído (S3-compatible)
- PostgreSQL + TimescaleDB: Banco analítico com extensões para séries temporais
- Redis: Cache de métricas de baixa latência
- Apache Airflow: Orquestração de pipelines batch

### Monitoramento
- Prometheus: Coleta de métricas
- Grafana: Visualização e dashboards
- AlertManager: Sistema de alertas para violações de SLA

### Segurança
- Encriptação TLS/SSL em todas as comunicações
- Mascaramento de dados sensíveis (LGPD)
- Autenticação JWT + RBAC
- Auditoria completa de acessos

## Estrutura do Repositório

```
projeto_santander_dm/
├── src/                    # Código fonte
│   ├── ingestion/         # Extração de dados (Kafka, APIs)
│   ├── processing/        # Transformação (Bronze→Silver→Gold)
│   ├── storage/           # Gerenciadores de banco (Postgres, ClickHouse)
│   ├── observability/     # Monitoring, tracing, alertas
│   ├── security/          # JWT, RBAC, masking, audit
│   └── api/               # APIs REST (FastAPI)
│
├── dags/                   # DAGs do Airflow
├── tests/                  # Testes unitários e end-to-end
├── config/                 # Configurações
│   ├── docker/            # Dockerfiles e docker-compose
│   ├── kafka/             # Configs Kafka (JAAS, SSL)
│   ├── monitoring/        # Prometheus, Grafana, AlertManager
│   └── terraform/         # Infra estrutura como código
│
├── docs/                   # Documentação técnica
│   ├── arquitetura/       # Diagramas e design
│   ├── setup/             # Guias de instalação
│   └── apresentacao/      # Relatórios executivos
│
└── scripts/                # Scripts utilitários
```

## Requisitos

### Software
- Python 3.11+
- Docker 20.10+ e Docker Compose 2.0+
- 8GB RAM mínimo (16GB recomendado)
- 20GB espaço em disco

### Variáveis de Ambiente

Copie o arquivo `.env.example` para `.env` e configure:

```bash
# Kafka
KAFKA_BROKER=localhost:9092

# PostgreSQL
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=santander_stocks
POSTGRES_USER=admin
POSTGRES_PASSWORD=admin123

# MinIO
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=admin
MINIO_SECRET_KEY=admin123

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379

# Monitoring
PROMETHEUS_PORT=9090
GRAFANA_PORT=3000
```

## Instalação

### 1. Clonar o repositório

```bash
git clone <repository_url>
cd projeto_santander_dm
```

### 2. Criar ambiente Python

```bash
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate     # Windows

pip install -r requirements.txt
```

### 3. Subir infraestrutura

```bash
cd config/docker
docker-compose up -d
```

Aguarde 2-3 minutos para inicialização.

### 4. Validar serviços

```bash
# Verificar status
docker-compose ps

# Testar conectividade
python -c "from src.storage.database_manager import PostgreSQLManager; db = PostgreSQLManager(); print('OK')"
```

## Execução

### Modo Development (local)

```bash
# Iniciar producer Kafka
python -m src.ingestion.streaming.kafka_producer

# Iniciar consumer e processing
python -m src.ingestion.streaming.kafka_consumer

# Subir API REST
uvicorn src.api.main:app --reload --port 8000
```

### Modo Production (Airflow)

```bash
# Inicializar Airflow
cd dags
airflow db init
airflow users create --username admin --password admin --firstname Admin --lastname User --role Admin --email admin@example.com

# Iniciar scheduler e webserver
airflow scheduler &
airflow webserver -p 8080

# Ativar DAGs via UI: http://localhost:8080
```

### Acessar Interfaces

- Airflow: http://localhost:8080
- Grafana: http://localhost:3000 (admin/admin)
- Prometheus: http://localhost:9090
- MinIO Console: http://localhost:9001 (admin/admin123)

## Testes

```bash
# Rodar todos os testes
pytest tests/ -v

# Testes específicos
pytest tests/test_pipeline.py -v
pytest tests/test_data_masking.py -v

# Com cobertura
pytest tests/ --cov=src --cov-report=html
```

Cobertura atual: 71% (38/53 testes passing)

## Pipelines Disponíveis

### 1. Pipeline Bronze (Ingestão)
- Extrai cotações do Yahoo Finance
- Publica no Kafka (topic: stock_prices)
- Armazena raw data em MinIO (formato Parquet)

### 2. Pipeline Silver (Limpeza)
- Valida qualidade dos dados
- Remove duplicatas e outliers
- Aplica transformações (cálculo de variações, médias móveis)
- Persiste em PostgreSQL

### 3. Pipeline Gold (Agregação)
- Calcula métricas agregadas (média diária, máxima, mínima)
- Gera views materializadas para consultas rápidas
- Atualiza cache Redis para speed layer

## Monitoramento

### Métricas Coletadas

- Latência end-to-end do pipeline
- Taxa de processamento (msgs/segundo)
- Taxa de erros e retries
- Uso de recursos (CPU, memória, disco)
- Qualidade dos dados (completude, consistência)

### SLAs Configurados

- Latência Bronze→Silver: < 5 minutos
- Latência Silver→Gold: < 10 minutos
- Taxa de sucesso: > 99%
- Quality score: > 95%

Alertas são enviados via Slack/Teams quando SLAs são violados.

## Segurança e Compliance

### LGPD
- Dados sensíveis (CPF, IDs) são mascara dos antes de persistência
- Hashing irreversível com salt rotativo
- Logs de auditoria com retenção de 2 anos
- Direito ao esquecimento implementado

### Autenticação
- JWT tokens com expiração de 24h
- Role-Based Access Control (RBAC):
  - `admin`: acesso total
  - `analyst`: leitura + escrita em pipelines
  - `viewer`: apenas leitura

### Comunicação
- TLS 1.3 em todas as conexões
- Certificados gerenciados via Vault (produção)
- Secrets armazenados em variáveis de ambiente

## Troubleshooting

### Kafka não conecta

```bash
# Verificar se broker está rodando
docker logs kafka-broker

# Testar conectividade
kafkacat -b localhost:9092 -L
```

### PostgreSQL connection refused

```bash
# Verificar status
docker exec -it postgres psql -U admin -d santander_stocks -c "SELECT 1"

# Recriar banco se necessário
docker-compose down -v
docker-compose up -d postgres
```

### MinIO access denied

```bash
# Validar credenciais
mc alias set local http://localhost:9000 admin admin123
mc ls local/bronze
```

## Licença

Propriedade da Academia Santander. Uso restrito para fins educacionais.

---

**Última atualização**: 14/02/2026  
**Versão**: 1.0.0  
**Status**: Produção
