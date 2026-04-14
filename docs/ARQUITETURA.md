# 🏗️ ARQUITETURA - Santander Data Management Pipeline

## 📊 Diagrama Principal

```mermaid
flowchart TB
    subgraph Sources["🌐 FONTES DE DADOS"]
        YF["Yahoo Finance API<br/>Dados Reais (BR, US, EU)"]
        SYNTH["Gerador Sintético<br/>Testes de Carga"]
    end

    subgraph Ingestion["📥 INGESTÃO"]
        PRODUCER["Kafka Producer<br/>Port: 9092"]
        TOPIC["Topic: stock-prices<br/>Partitions: 10<br/>Replication: 1"]
        PRODUCER --> TOPIC
    end

    subgraph Processing["⚙️ PROCESSAMENTO (ETL)"]
        CONSUMER["Kafka Consumer<br/>Group: pipeline"]
        
        subgraph Bronze["🥉 BRONZE (Raw)"]
            B_PROC["Processor<br/>- Schema validation<br/>- Deduplication"]
            B_MINIO["MinIO Bucket<br/>santander-bronze"]
            B_PROC --> B_MINIO
        end
        
        subgraph Silver["🥈 SILVER (Clean)"]
            S_PROC["Processor<br/>- Data cleaning<br/>- Type conversion<br/>- Masking (LGPD)"]
            S_MINIO["MinIO Bucket<br/>santander-silver"]
            S_PROC --> S_MINIO
        end
        
        subgraph Gold["🥇 GOLD (Aggregated)"]
            G_PROC["Processor<br/>- Volatility calc<br/>- Aggregations<br/>- Business logic"]
            G_MINIO["MinIO Bucket<br/>santander-gold"]
            G_PROC --> G_MINIO
        end
        
        CONSUMER --> B_PROC
        B_MINIO --> S_PROC
        S_MINIO --> G_PROC
    end

    subgraph Observability["📊 OBSERVABILIDADE"]
        PROM["Prometheus<br/>Port: 9090<br/>Metrics Collection"]
        GRAF["Grafana<br/>Port: 3000<br/>Dashboards"]
        EXPORTER["Prometheus Exporter<br/>Port: 8000"]
        
        EXPORTER --> PROM
        PROM --> GRAF
    end

    subgraph Security["🔒 SEGURANÇA"]
        MASK["Data Masking<br/>7 técnicas LGPD"]
        SSL["SSL/TLS<br/>Kafka + MinIO"]
        IAM["IAM/RBAC<br/>Access Control"]
    end

    YF --> PRODUCER
    SYNTH --> PRODUCER
    TOPIC --> CONSUMER
    
    Processing -.-> EXPORTER
    S_PROC -.-> MASK
    
    style Sources fill:#e1f5ff
    style Ingestion fill:#fff4e1
    style Processing fill:#e8f5e9
    style Observability fill:#f3e5f5
    style Security fill:#ffebee
    
    style Bronze fill:#cd7f32,color:#fff
    style Silver fill:#c0c0c0
    style Gold fill:#ffd700
```

## 🔄 Fluxo de Dados Detalhado

```mermaid
sequenceDiagram
    participant API as Yahoo Finance API
    participant P as Kafka Producer
    participant K as Kafka (Topic)
    participant C as Consumer
    participant Br as Bronze Layer
    participant Si as Silver Layer
    participant Go as Gold Layer
    participant M as MinIO S3
    participant Pro as Prometheus
    participant Gr as Grafana

    API->>P: Fetch stock data (JSON)
    P->>K: Publish messages (batch)
    K->>C: Poll messages (1000/batch)
    
    C->>Br: Process raw data
    Br->>Br: Validate schema
    Br->>M: Save Parquet (bronze/)
    Br->>Pro: Export metrics
    
    Br->>Si: Transform data
    Si->>Si: Clean + Mask PII
    Si->>M: Save Parquet (silver/)
    Si->>Pro: Export metrics
    
    Si->>Go: Aggregate data
    Go->>Go: Calculate volatility
    Go->>M: Save Parquet (gold/)
    Go->>Pro: Export metrics
    
    Pro->>Gr: Scrape metrics (5s)
    Gr-->>User: Display dashboards
```

## 🎯 Arquitetura Kappa

```mermaid
graph LR
    subgraph "Stream Processing (Kappa)"
        K[Kafka<br/>Source of Truth] --> B[Bronze<br/>Immutable]
        B --> S[Silver<br/>Reprocessable]
        S --> G[Gold<br/>Materialized Views]
    end
    
    subgraph "Advantages"
        A1["✓ Single pipeline (batch = micro-batch)"]
        A2["✓ Reprocessing by offset reset"]
        A3["✓ No batch/streaming code duplication"]
        A4["✓ Event sourcing native"]
    end
    
    style K fill:#ff6b6b
    style B fill:#cd7f32,color:#fff
    style S fill:#c0c0c0
    style G fill:#ffd700
```

## 🏛️ Medallion Architecture (Databricks Pattern)

```mermaid
flowchart LR
    subgraph Bronze["🥉 BRONZE<br/>(Raw/Landing)"]
        B1["Schema-on-read"]
        B2["No transformations"]
        B3["Append-only"]
        B4["Audit trail"]
    end
    
    subgraph Silver["🥈 SILVER<br/>(Refined/Curated)"]
        S1["Schema enforced"]
        S2["Data quality checks"]
        S3["Deduplication"]
        S4["PII masking"]
    end
    
    subgraph Gold["🥇 GOLD<br/>(Business/Aggregated)"]
        G1["Feature engineering"]
        G2["Aggregations"]
        G3["Denormalization"]
        G4["ML-ready"]
    end
    
    Bronze --> Silver
    Silver --> Gold
    
    Gold --> DS[Data Scientists]
    Gold --> DA[Data Analysts]
    Gold --> BI[BI Tools]
```

## 🔐 Camadas de Segurança

```mermaid
flowchart TD
    subgraph Network["1️⃣ REDE"]
        N1["Docker Network Isolada"]
        N2["Firewall Rules"]
        N3["VPC (Cloud)"]
    end
    
    subgraph Transport["2️⃣ TRANSPORTE"]
        T1["Kafka SSL/TLS"]
        T2["MinIO HTTPS"]
        T3["Certificate Rotation"]
    end
    
    subgraph Application["3️⃣ APLICAÇÃO"]
        A1["IAM Policies"]
        A2["RBAC"]
        A3["API Keys"]
    end
    
    subgraph Data["4️⃣ DADOS"]
        D1["Masking (7 técnicas)"]
        D2["Encryption at Rest"]
        D3["Encryption in Transit"]
    end
    
    subgraph Monitoring["5️⃣ MONITORAMENTO"]
        M1["Audit Logs"]
        M2["Security Alerts"]
        M3["Anomaly Detection"]
    end
    
    Network --> Transport
    Transport --> Application
    Application --> Data
    Data --> Monitoring
    
    style Network fill:#ffebee
    style Transport fill:#fce4ec
    style Application fill:#f3e5f5
    style Data fill:#ede7f6
    style Monitoring fill:#e8eaf6
```

## 📊 Componentes e Tecnologias

| Componente | Tecnologia | Porta | Função |
|------------|-----------|-------|--------|
| **Message Broker** | Apache Kafka 2.6 | 9092 | Stream ingestion |
| **Coordination** | Zookeeper | 2181 | Kafka coordination |
| **Storage** | MinIO (S3-compatible) | 9000, 9001 | Data Lake |
| **Metrics** | Prometheus | 9090 | Time-series DB |
| **Dashboards** | Grafana | 3000 | Visualization |
| **Processing** | Python + Pandas | - | ETL logic |
| **Format** | Parquet + Snappy | - | Columnar storage |
| **Orchestration** | Custom Orchestrator | - | Pipeline coordination |

## 🚀 Escalabilidade

```mermaid
flowchart TB
    subgraph Current["📍 ATUAL (MVP)"]
        C1["1 Kafka Partition"]
        C2["1 Consumer"]
        C3["~15 msg/s"]
        C4["Single Node"]
    end
    
    subgraph Scaled["🚀 ESCALADO (Produção)"]
        S1["10 Partitions"]
        S2["Consumer Group (10 instances)"]
        S3["~1000+ msg/s"]
        S4["3-node cluster"]
    end
    
    subgraph Cloud["☁️ CLOUD (Futuro)"]
        CL1["Kafka Managed Service (MSK)"]
        CL2["Auto-scaling (K8s)"]
        CL3["~1M+ msg/s"]
        CL4["Multi-region"]
    end
    
    Current --> Scaled
    Scaled --> Cloud
    
    style Current fill:#fff4e1
    style Scaled fill:#e8f5e9
    style Cloud fill:#e3f2fd
```

## 🔄 Data Flow Performance

```mermaid
gantt
    title Pipeline Processing Time Breakdown
    dateFormat X
    axisFormat %s

    section Infrastructure
    Kafka Connect    :0, 50ms
    
    section Bronze
    Consume Kafka    :50ms, 10000ms
    Validate Schema  :10050ms, 100ms
    Write Parquet    :10150ms, 140ms
    
    section Silver  
    Read Bronze      :10290ms, 50ms
    Clean Data       :10340ms, 200ms
    Mask PII         :10540ms, 100ms
    Write Parquet    :10640ms, 60ms
    
    section Gold
    Read Silver      :10700ms, 50ms
    Calc Volatility  :10750ms, 500ms
    Write Parquet    :11250ms, 50ms
```

**Bottleneck identificado**: Kafka Consume (86% do tempo)  
**Solução**: Aumentar partições de 1→10 e usar consumer group

## 📁 Estrutura de Dados no MinIO

```
santander-bronze/
├── bronze/
│   └── dt=2026-02-22/
│       ├── raw_data.parquet
│       └── _metadata
│
santander-silver/
├── silver/
│   └── dt=2026-02-22/
│       ├── clean_data.parquet
│       └── _metadata
│
santander-gold/
├── gold/
│   └── dt=2026-02-22/
│       ├── volatility.parquet
│       ├── aggregations.parquet
│       └── _metadata
```

---

## 🎯 Decisões Arquiteturais (ADRs)

### ADR-001: Porque Kappa em vez de Lambda?
**Decisão**: Arquitetura Kappa (stream-only)  
**Alternativa**: Lambda (batch + stream)  
**Justificativa**:
- ✅ Uma única pipeline (menos código)
- ✅ Reprocessing via offset reset
- ✅ Event sourcing natural
- ✅ Menor complexidade operacional

### ADR-002: Porque MinIO em vez de S3?
**Decisão**: MinIO (S3-compatible)  
**Alternativa**: AWS S3  
**Justificativa**:
- ✅ On-premises para MVP/dev
- ✅ API compatível (migração fácil)
- ✅ Sem custo de cloud
- ✅ Performance local superior em testes

### ADR-003: Porque Parquet em vez de JSON/CSV?
**Decisão**: Parquet com compressão Snappy  
**Alternativa**: JSON, CSV, Avro  
**Justificativa**:
- ✅ 90% menor que CSV
- ✅ Columnar (queries analíticas rápidas)
- ✅ Schema evolution
- ✅ Suporte nativo em Spark/Pandas

---

**Última atualização**: 22/02/2026  
**Versão**: 2.0  
**Arquiteto**: Equipe Data Engineering
