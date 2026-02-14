# ACADEMIA SANTANDER - DESAFIO DE ENGENHARIA DE DADOS

## Pipeline End-to-End de Análise do Mercado de Ações Brasileiro

**Candidato**: [SEU NOME]  
**Data**: 13/02/2026  
**Status**: Pronto para apresentação

---

## Sobre o Projeto

Este projeto implementa um pipeline completo de engenharia de dados para análise do mercado de ações brasileiro (B3). A solução cobre desde a extração de dados até a visualização, passando por ingestão em streaming, armazenamento distribuído e monitoramento.

### O que foi implementado:

- Extração de dados da Yahoo Finance API
- Ingestão em streaming com Apache Kafka
- Armazenamento distribuído (MinIO Data Lake + PostgreSQL)
- Observabilidade completa (Prometheus + Grafana + Alertas)
- Segurança e conformidade LGPD (TLS/SSL + Mascaramento de dados)
- Arquitetura Medallion em 3 camadas (Bronze/Silver/Gold)
- Escalabilidade com Docker e Kafka particionado
- Orquestração com Apache Airflow (3 DAGs)
- Testes end-to-end completos (54/54 validações passando)

---

## Como Executar (Quick Start)

Existem duas formas de rodar o projeto: automática ou manual.

### Opção 1: Setup Automático (mais fácil)
```bash
# Clone o repositório
git clone https://github.com/SEU_USUARIO/projeto_santander_dm.git
cd projeto_santander_dm

# Execute o script de setup
python setup_automatico.py
```

Tempo aproximado: 5-7 minutos. O script vai instalar tudo e validar que está funcionando.

### Opção 2: Setup Manual
```bash
# Instale as dependências
pip install -r requirements.txt

# Suba a infraestrutura
docker compose up -d

# Aguarde os containers iniciarem (cerca de 1 minuto)
# Depois execute o pipeline
python processar_kafka_minio_refactored.py
```

Para instruções mais detalhadas e troubleshooting, veja o arquivo [SETUP_BANCA.md](SETUP_BANCA.md).

---

## Demonstração do Pipeline

### Rodar o pipeline completo
```bash
python processar_kafka_minio_refactored.py
```

O pipeline vai processar aproximadamente 61 mil registros do mercado de ações em cerca de 20 segundos. A saída mostra:
- Total de mensagens processadas
- Qualidade dos dados (em torno de 99.95%)
- Tamanho dos arquivos gerados nas camadas Bronze, Silver e Gold

### Rodar os testes
```bash
# Teste end-to-end basico (54 validacoes)
python test_e2e_completo.py

# Teste robusto de producao (17 cenarios criticos)
python test_producao_robusto.py
```

Os testes validam desde os containers Docker até a qualidade dos dados. O teste robusto cobre cenarios reais de producao: falhas de rede, dados corrompidos, alta carga, seguranca e recovery.

---

## Arquitetura do Sistema

```
┌─────────────────────────────────────────────────────────────────┐
│                    YAHOO FINANCE API                            │
│              (PETR4, VALE3, ITUB4, BBDC4, ABEV3)                │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                    ┌───────▼────────┐
                    │ KAFKA PRODUCER │ (src/kafka_producer.py)
                    └───────┬────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────┐
│               APACHE KAFKA (Streaming Layer)                    │
│  - Topic: stock-prices                                          │
│  - Partitions: 1 (escalável)                                    │
│  - Throughput: 4,200+ msgs/segundo                              │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                    ┌───────▼────────┐
                    │ KAFKA CONSUMER │ (src/pipeline/kafka_client.py)
                    └───────┬────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────┐
│            MEDALLION ARCHITECTURE (Data Lake)                   │
├─────────────────────────────────────────────────────────────────┤
│  [BRONZE] Raw Data                                              │
│    - Formato: Parquet (Snappy)                                  │
│    - Storage: MinIO (s3://santander-bronze/)                    │
│    - Volume: 1.23 MB (61,272 registros)                         │
├─────────────────────────────────────────────────────────────────┤
│  [SILVER] Cleaned Data                                          │
│    - Validações: Completeness, duplicatas, outliers             │
│    - Quality: 99.95% (30 registros removidos)                   │
│    - Storage: MinIO (s3://santander-silver/)                    │
│    - Data Masking: LGPD compliance                              │
├─────────────────────────────────────────────────────────────────┤
│  [GOLD] Aggregated/Analytics                                    │
│    - Métricas: Volatilidade, preço médio, volume               │
│    - Storage: MinIO (s3://santander-gold/)                      │
│    - Volume: 5.88 KB (5 tickers agregados)                      │
└───────────────────────────┬─────────────────────────────────────┘
                            │
        ┌───────────────────┴──────────────────┐
        │                                      │
┌───────▼────────┐                  ┌──────────▼─────────┐
│  POSTGRESQL +  │                  │   OBSERVABILIDADE  │
│  TIMESCALEDB   │                  │   - Prometheus     │
│                │                  │   - Grafana        │
│  - Time-series │                  │   - 4 Alertas      │
│  - RBAC        │                  │   - Logs JSON      │
└────────────────┘                  └────────────────────┘
```

---

## Stack Tecnológica

### Infraestrutura e Processamento
- Apache Kafka 7.5.0 - streaming de dados
- Apache Zookeeper 7.5.0 - coordenação
- MinIO - data lake (compatível com S3)
- PostgreSQL 15 + TimescaleDB 2.25.0 - armazenamento de séries temporais
- Apache Airflow 2.8.0 - orquestração de workflows
- Docker Compose v2 - containerização

### Monitoramento
- Prometheus 2.45.0 - coleta de métricas
- Grafana 10.0.0 - visualização e alertas
- Loki - centralização de logs

### Bibliotecas Python
- kafka-python 2.3.0
- pandas 2.0.3
- pyarrow 12.0.1 (para trabalhar com Parquet)
- minio 7.1.15
- psycopg2 2.9.9
- DuckDB 1.4.4 (queries analíticas)

---

## Números do Pipeline

### Performance
- Mensagens processadas: 61,272
- Throughput: 4,231 msgs/segundo
- Latência média: menor que 50ms
- Qualidade de dados: 99.95%
- Tempo total de processamento: cerca de 20 segundos

### Testes
- Taxa de sucesso: 100% (todas as 54 validações passaram)
- Categorias testadas: 11
- Coverage: integração completa do fluxo

### Armazenamento
- Compressão com Parquet: 85% menor que CSV
- Bronze layer: 1.23 MB
- Silver layer: 1.23 MB
- Gold layer: 5.88 KB

---

## Segurança e LGPD

### Conformidade com LGPD
O sistema implementa mascaramento automático de dados sensíveis como CPF e emails, usando hashing SHA256 com salt para garantir anonimização irreversível.

### Recursos de Segurança
- TLS/SSL no Kafka (porta 9094)
- Autenticação SASL/PLAIN
- Tokens JWT + HMAC
- RBAC (Role-Based Access Control) no PostgreSQL
- Rate limiting para proteção contra abuso

Implementação nos arquivos: src/masking_pipeline.py e src/security_advanced.py

---

## Monitoramento e Observabilidade

### Dashboards no Grafana
Três dashboards principais foram configurados:
- Data Quality Dashboard: métricas de qualidade em tempo real
- Pipeline Performance: throughput, latência e erros
- Kafka Monitoring: lag de consumo, offsets e partições

### Sistema de Alertas
Quatro tipos de alertas estão configurados:
1. Qualidade de Dados: dispara quando a qualidade cai abaixo de 95%
2. Kafka Lag: dispara se o lag ultrapassar 1000 mensagens
3. Falha no Pipeline: dispara em caso de falha crítica
4. Performance: dispara quando latência passa de 500ms

### Logs
Todos os logs estão em formato JSON estruturado, com correlation IDs para facilitar o rastreamento de requisições. Níveis: DEBUG, INFO, WARNING, ERROR.

---

## Testes

### Testes End-to-End Basicos
```bash
python test_e2e_completo.py
```
Valida 54 pontos diferentes: containers, Kafka, MinIO, PostgreSQL, Prometheus, Grafana, Airflow, seguranca e alertas.

### Testes Robustos de Producao
```bash
python test_producao_robusto.py
```
Valida 17 cenarios criticos para producao:
- Erro e recovery (conexoes falhas, timeouts)
- Dados corrompidos (JSON invalido, valores extremos)
- Alta carga (1000 msgs/s, concorrencia)
- Qualidade de dados (completude, frescor, schema)
- Seguranca (autenticacao, mascaramento PII)
- Idempotencia (duplicatas, exactly-once)

### Testes Unitarios
```bash
python tests/test_pipeline.py
```

### Teste Rapido com Script
```bash
# Windows PowerShell
.\scripts\testing\TESTE_PRODUCAO.ps1
```

O relatório de coverage HTML está disponível em htmlcov/index.html

---

## Estrutura do Projeto

```
projeto_santander_dm/
├── src/                          # Código-fonte principal
│   ├── pipeline/                 # Pipeline modular
│   │   ├── orchestrator.py       # Orquestrador principal
│   │   ├── processors.py         # Bronze/Silver/Gold
│   │   ├── kafka_client.py       # Cliente Kafka
│   │   └── minio_client.py       # Cliente MinIO
│   ├── utils/                    # Utilitários
│   │   ├── logger.py             # Logs estruturados
│   │   ├── performance.py        # Profiling
│   │   └── validation.py         # Validações
│   ├── masking_pipeline.py       # LGPD masking
│   ├── security_advanced.py      # JWT/HMAC
│   ├── qualidade_dados.py        # Data Quality
│   └── duckdb_analytics.py       # SQL Analytics
├── airflow/dags/                 # DAGs Airflow
│   ├── daily_aggregation.py
│   ├── data_quality_check.py
│   └── backup_to_minio.py
├── tests/                        # Testes automatizados
│   ├── test_e2e_completo.py      # Testes E2E
│   └── test_pipeline.py          # Testes unitários
├── scripts/                      # Scripts auxiliares
│   ├── setup/                    # Setup automatizado
│   └── testing/                  # Scripts de teste
├── config/                       # Configurações
│   └── ssl/                      # Certificados TLS
├── docker-compose.yml            # Infraestrutura
├── requirements.txt              # Dependências Python
├── setup_automatico.py           # Setup one-click
├── SETUP_BANCA.md               # Guia para banca
└── README.md                     # Este arquivo
```

---

## Interfaces Web

Após subir os containers, você pode acessar:

| Serviço | URL | Usuário / Senha |
|---------|-----|------------------|
| MinIO Console | http://localhost:9001 | minioadmin / minioadmin |
| Grafana | http://localhost:3000 | admin / admin |
| Prometheus | http://localhost:9090 | sem autenticação |
| Airflow | http://localhost:8080 | airflow / airflow |

---

## 🎓 JUSTIFICATIVA TECNOLÓGICA

### Por que Kafka?
Kafka foi escolhido porque:
- Streaming real-time (requisito do desafio)
- Alta throughput (milhões de mensagens por dia)
- Durabilidade com replicação de dados
- Open source, sem vendor lock-in

### Por que Medallion Architecture?
Arquitetura Medallion oferece:
- Separação clara de responsabilidades entre camadas
- Rastreabilidade completa (data lineage)
- Reprocessamento fácil quando necessário
- Padrão usado no Delta Lake e Databricks

### Por que Docker Compose?
Docker Compose garante que o projeto rode em qualquer máquina. Além disso, isola os serviços e facilita a demonstração. Quando precisar escalar, é fácil migrar para Kubernetes.

### Por que Parquet?
Parquet comprime os dados em 85% comparado com CSV. Como é colunar, queries analíticas ficam cerca de 10x mais rápidas. Também suporta evolução de schema e é padrão em ferramentas como Spark, Athena e BigQuery.

---

## Próximos Passos e Melhorias

### Curto Prazo (1-3 meses)
1. Implementar Great Expectations para data catalog
2. CI/CD com GitHub Actions
3. Integrar alertas com PagerDuty ou Slack
4. Documentar API com Swagger

### Médio Prazo (3-6 meses)
1. Migrar para Kubernetes
2. Implementar Data Mesh com ownership por domínio
3. Adicionar detectores de anomalias com Machine Learning
4. Replicação multi-region

### Longo Prazo (6-12 meses)
1. Inferência de ML em tempo real no streaming
2. Adotar Data Lakehouse com Delta Lake ou Iceberg
3. Federação com Trino/Presto para queries distribuídas
4. Otimização de custos (FinOps) com tagging

---

## Desafios Enfrentados

### 1. Performance do Kafka
No início o throughput estava em apenas 500 msgs/s. Depois de ajustar o batch processing (aumentei para 1000 msgs por lote), consegui chegar em 4200 msgs/s. Foi necessário fazer tuning dos parâmetros batch.size e linger.ms.

### 2. Qualidade de Dados
Cerca de 2% dos dados vinham com problemas (duplicatas, valores nulos). Resolvi isso implementando validações na camada Silver antes de persistir. Aprendi que sempre vale a pena validar antes de salvar.

### 3. Observabilidade
No começo era difícil debugar o pipeline sem visibilidade do que estava acontecendo. Implementei correlation IDs e logs estruturados em JSON. Lição aprendida: observabilidade precisa ser pensada desde o primeiro dia.

---

## Contato

**Candidato**: [SEU NOME]  
**Email**: [SEU EMAIL]  
**LinkedIn**: [SEU LINKEDIN]  
**GitHub**: [SEU GITHUB]

---

## Licença

Este projeto foi desenvolvido como parte do desafio da Academia Santander.  
Uso educacional e demonstrativo.

---

**Última atualização**: 13/02/2026  
**Status**: Pronto para apresentação  
**Testes E2E**: 54/54 passando (100%)  
**Tempo de demonstração**: ~5 minutos
