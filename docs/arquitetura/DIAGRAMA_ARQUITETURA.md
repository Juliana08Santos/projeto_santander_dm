# Arquitetura do Sistema - Pipeline de Engenharia de Dados

## Visão Geral - Arquitetura Lambda

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         SOURCES (Fontes de Dados)                        │
│                                                                          │
│   ┌──────────────┐     ┌──────────────┐     ┌──────────────┐          │
│   │ Yahoo Finance│     │   BCB API    │     │ Dados Batch  │          │
│   │  (Streaming) │     │  (Extração)  │     │   (CSV/JSON) │          │
│   └──────┬───────┘     └──────┬───────┘     └──────┬───────┘          │
│          │                     │                     │                  │
└──────────┼─────────────────────┼─────────────────────┼──────────────────┘
           │                     │                     │
           ▼                     ▼                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      INGESTION LAYER (Ingestão)                         │
│                                                                          │
│   ┌────────────────────────────────────────────────────┐               │
│   │              APACHE KAFKA (9092)                    │               │
│   │  Topic: stock_prices (3 partições, RF=1)           │               │
│   │  - Producer: StockDataProducer                      │               │
│   │  - Consumer: StockDataConsumer (micro-batches)      │               │
│   │  - Security: TLS/SSL, SASL/PLAIN                   │               │
│   └──────────────────┬─────────────────────────────────┘               │
│                      │                                                  │
└──────────────────────┼──────────────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                  BATCH LAYER (Processamento Batch)                       │
│                                                                          │
│   ┌──────────────────────────────────────────────────────────┐         │
│   │  MinIO Data Lake (S3-Compatible) - Port 9000/9001        │         │
│   │                                                           │         │
│   │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │         │
│   │  │    BRONZE    │  │    SILVER    │  │     GOLD     │  │         │
│   │  │  (Raw Data)  │→│   (Cleaned)  │→│  (Aggregated)│  │         │
│   │  │              │  │              │  │              │  │         │
│   │  │ formato:     │  │ formato:     │  │ formato:     │  │         │
│   │  │ Parquet      │  │ Parquet      │  │ Parquet      │  │         │
│   │  │              │  │              │  │              │  │         │
│   │  │ partição:    │  │ validação:   │  │ agregação:   │  │         │
│   │  │ dt=YYYY-MM-DD│  │ - Nulos      │  │ - Diária     │  │         │
│   │  │              │  │ - Outliers   │  │ - Por ticker │  │         │
│   │  │              │  │ - Duplicatas │  │ - Métricas   │  │         │
│   │  └──────────────┘  └──────────────┘  └──────────────┘  │         │
│   └──────────────────────────────────────────────────────────┘         │
│                                                                          │
│   ┌──────────────────────────────────────────────────────────┐         │
│   │  PostgreSQL + TimescaleDB (Port 5432)                    │         │
│   │  - Hypertables para séries temporais                      │         │
│   │  - Materialized Views                                     │         │
│   │  - Indexes otimizados                                     │         │
│   └──────────────────────────────────────────────────────────┘         │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                  SPEED LAYER (Streaming em Tempo Real)                   │
│                                                                          │
│   ┌──────────────────────────────────────────────────────────┐         │
│   │           REDIS (Cache) - Port 6379                       │         │
│   │  - Métricas de baixa latência (TTL: 24h)                 │         │
│   │  - Preços em tempo real                                   │         │
│   │  - Alertas de anomalias                                   │         │
│   │  - Médias móveis instantâneas                             │         │
│   └──────────────────────────────────────────────────────────┘         │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                   SERVING LAYER (Camada de Consulta)                    │
│                                                                          │
│   ┌──────────────────────────────────────────────────────────┐         │
│   │       Lambda Query Merger                                 │         │
│   │  - Combina dados batch (PostgreSQL) + speed (Redis)      │         │
│   │  - Latência < 100ms para queries                          │         │
│   │  - Fallback automático se Redis falhar                    │         │
│   └──────────────────────────────────────────────────────────┘         │
│                                                                          │
│   ┌──────────────────────────────────────────────────────────┐         │
│   │       FastAPI REST (Port 8000)                            │         │
│   │  GET /stocks/{ticker}/latest                              │         │
│   │  GET /stocks/{ticker}/history                             │         │
│   │  GET /analytics/metrics                                   │         │
│   │  POST /alerts/configure                                   │         │
│   └──────────────────────────────────────────────────────────┘         │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                ORCHESTRATION & MONITORING (Orquestração)                 │
│                                                                          │
│   ┌──────────────────────────────────────────────────────────┐         │
│   │   Apache Airflow (Port 8080)                              │         │
│   │  - DAG 1: bronze_ingestion (a cada 5 min)                │         │
│   │  - DAG 2: silver_transformation (a cada 10 min)           │         │
│   │  - DAG 3: gold_analytics (diário às 00:00)               │         │
│   └──────────────────────────────────────────────────────────┘         │
│                                                                          │
│   ┌──────────────────────────────────────────────────────────┐         │
│   │   Prometheus (Port 9090)                                  │         │
│   │  - Coleta métricas de todas as camadas                   │         │
│   │  - Latência, throughput, erros                            │         │
│   │  - Scrape interval: 15s                                   │         │
│   └──────────────────────────────────────────────────────────┘         │
│                                                                          │
│   ┌──────────────────────────────────────────────────────────┐         │
│   │   Grafana (Port 3000)                                     │         │
│   │  - Dashboards: Pipeline Health, Data Quality, SLA        │         │
│   │  - Alertas via Slack/Teams                                │         │
│   └──────────────────────────────────────────────────────────┘         │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    SECURITY LAYER (Segurança)                            │
│                                                                          │
│   ┌──────────────────────────────────────────────────────────┐         │
│   │   - JWT Authentication (exp: 24h)                         │         │
│   │   - RBAC (Roles: admin, analyst, viewer)                 │         │
│   │   - Data Masking (CPF, IDs sensíveis)                    │         │
│   │   - TLS/SSL em todas as conexões                         │         │
│   │   - Audit Logs (retenção: 2 anos - LGPD)                │         │
│   └──────────────────────────────────────────────────────────┘         │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## Fluxo de Dados Detalhado

### 1. Ingestão (Producer → Kafka)

```
┌──────────────┐    publish    ┌────────────────┐
│ Yahoo Finance│ ──────────────>│  Kafka Topic   │
│   API        │  stock_prices  │  (3 partições) │
└──────────────┘                └────────┬───────┘
                                         │
                                    consume (batch=100)
                                         ▼
                                ┌────────────────┐
                                │ Kafka Consumer │
                                │ (micro-batches)│
                                └────────┬───────┘
                                         │
                                         ▼
```

### 2. Processamento Medallion (Bronze → Silver → Gold)

```
BRONZE (Raw)                SILVER (Cleaned)            GOLD (Analytics)
─────────────              ──────────────────          ─────────────────
│ ticker                    │ ticker                    │ ticker
│ date                      │ date                      │ date
│ open                      │ open         │            │ avg_price
│ high                      │ high         │            │ max_price
│ low                       │ low          │ validação  │ min_price
│ close                     │ close        │ limpeza    │ volume_total
│ volume                    │ volume       │ outliers   │ volatilidade
│ dt (partition)            │ variation_%  │            │ tendencia
│                           │ sma_7        │            │
└─> MinIO                   │ sma_30       │            │
    bronze/                 └─> MinIO      │            └─> PostgreSQL
    dt=2026-02-14/              silver/    │                gold_metrics
    part-0001.parquet           dt=...     │                (views)
                                            │
                                            └─> PostgreSQL
                                                timescale_stocks
```

### 3. Query unificada (Batch + Speed)

```
Cliente API
    │
    │ GET /stocks/PETR4/latest
    │
    ▼
┌────────────────────────┐
│  Serving Layer         │
│  (Lambda Merger)       │
└───────┬────────────────┘
        │
        ├─────────────────┐
        │                 │
        ▼                 ▼
    ┌──────┐          ┌───────┐
    │ Redis│          │ Postgres│
    │(speed)│          │ (batch) │
    └──┬───┘          └───┬─────┘
       │                  │
       │ preço real-time  │ histórico
       │ (< 5s atrás)     │ (últimos 30 dias)
       │                  │
       └────────┬─────────┘
                │
                ▼ merge
          ┌──────────────┐
          │  JSON Result │
          │  {           │
          │   "current": │
          │   "history": │
          │   "source":  │
          │  }           │
          └──────────────┘
```

---

## Componentes e Portas

| Componente | Porta | Função |
|-----------|-------|--------|
| Kafka Broker | 9092 | Streaming de mensagens |
| Zookeeper | 2181 | Coordenação Kafka |
| MinIO | 9000, 9001 | Data Lake (Bronze/Silver/Gold) |
| PostgreSQL | 5432 | Batch storage (TimescaleDB) |
| Redis | 6379 | Speed layer cache |
| Airflow Webserver | 8080 | Orquestração DAGs |
| FastAPI | 8000 | REST API |
| Prometheus | 9090 | Métricas |
| Grafana | 3000 | Visualização |
| AlertManager | 9093 | Sistema de alertas |

---

## SLAs e Garantias

### Latência
- **Ingestão (Kafka → MinIO)**: < 30 segundos (P95)
- **Bronze → Silver**: < 5 minutos (P95)
- **Silver → Gold**: < 10 minutos (P95)
- **Query API**: < 100ms (P99)

### Disponibilidade
- **Kafka**: 99.9% (3 brokers, RF=2 em produção)
- **MinIO**: 99.99% (4 nodes, EC=4 em produção)
- **PostgreSQL**: 99.95% (replica streaming)
- **API**: 99.9% (load balancer + 3 instâncias)

### Qualidade de Dados
- **Completude**: > 99%
- **Consistência**: > 98%
- **Pontualidade**: > 95% (dados < 5 min)
- **Validação**: 100% dos dados validados

---

## Segurança (LGPD Compliance)

### Em Trânsito
- TLS 1.3 em todas as conexões
- Certificados gerenciados (Let's Encrypt em produção)
- mTLS para comunicação inter-serviços

### Em Repouso
- Dados sensíveis mascarados antes de persistência
- Encriptação AES-256 em MinIO
- PostgreSQL com encryption at rest

### Acesso
- JWT tokens (exp: 24h, refresh: 7 dias)
- RBAC com 3 roles (admin, analyst, viewer)
- Audit logs completos (retenção: 730 dias)
- Rate limiting (100 req/min por usuário)

---

## Escalabilidade

### Horizontal Scaling
- **Kafka**: Aumentar partições (até 12)
- **MinIO**: Adicionar nodes (4 → 8 → 12)
- **API**: Adicionar réplicas (auto-scaling Kubernetes)
- **Consumer**: Paralelizar workers (até 12 = partições)

### Vertical Scaling
- **PostgreSQL**: Increase vCPUs/RAM (até 64GB RAM)
- **Redis**: Clustering (replica + sharding)

### Benchmarks
- **1,000 msgs/s**: Latência P95 < 30s
- **10,000 msgs/s**: Latência P95 < 45s
- **100,000 msgs/s**: Requer sharding Kafka (12 partições)

---

**Elaborado por**: Sistema de Engenharia Santander  
**Data**: 14/02/2026  
**Versão**: 1.0.0
