# CREDENCIAIS E CONFIGURACOES - PROJETO SANTANDER

## Todas as senhas e acessos em um so lugar

IMPORTANTE: Estas sao credenciais de DESENVOLVIMENTO para facilitar a demonstracao.
Em producao real, usar secrets manager (AWS Secrets Manager, HashiCorp Vault, etc).

---

## Servicos Docker (Locais)

### MinIO (Data Lake S3-compatible)
- **URL Console**: http://localhost:9001
- **URL API**: http://localhost:9000
- **Usuário**: `minioadmin`
- **Senha**: `minioadmin`
- **Buckets**:
  - santander-bronze
  - santander-silver
  - santander-gold
  - santander-masked
  - santander-duckdb
  - datalake
  - bronze, silver, gold

### PostgreSQL + TimescaleDB
- **Host**: localhost
- **Porta**: 5432
- **Database**: `santander_stocks`
- **Usuário**: `admin`
- **Senha**: `admin123`
- **Connection String**: 
  ```
  postgresql://admin:admin123@localhost:5432/santander_stocks
  ```

### Grafana (Dashboards e Alertas)
- **URL**: http://localhost:3000
- **Usuário**: `admin`
- **Senha**: `admin`
- **Nota**: Na primeira vez, pedirá para trocar senha - pode pular (Skip)

### Prometheus (Métricas)
- **URL**: http://localhost:9090
- **Autenticação**: Nenhuma (aberto)

### Apache Kafka
- **Bootstrap Servers**: localhost:9092 (PLAINTEXT)
- **Bootstrap Servers SSL**: localhost:9094 (TLS)
- **SASL Username**: `admin` (apenas para porta 9094)
- **SASL Password**: `admin-secret` (apenas para porta 9094)
- **Tópicos principais**:
  - stock-prices (produção)
  - test-ssl-topic (testes)

### Zookeeper
- **Host**: localhost
- **Porta**: 2181
- **Autenticação**: Nenhuma

### Apache Airflow
- **URL**: http://localhost:8080
- **Usuário**: `airflow`
- **Senha**: `airflow`
- **DAGs**:
  - daily_aggregation
  - data_quality_check
  - backup_to_minio

---

## 📁 CONFIGURAÇÕES DE AMBIENTE

### Arquivo: .env (se necessário criar)
```env
# Kafka
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_TOPIC=stock-prices

# MinIO
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_SECURE=false

# PostgreSQL
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=santander_stocks
POSTGRES_USER=admin
POSTGRES_PASSWORD=admin123

# Grafana
GRAFANA_URL=http://localhost:3000
GRAFANA_USER=admin
GRAFANA_PASSWORD=admin

# Prometheus
PROMETHEUS_URL=http://localhost:9090
```

### Arquivo: config.py
```python
# Credenciais hardcoded para facilitar demonstração
MINIO_CONFIG = {
    "endpoint": "localhost:9000",
    "access_key": "minioadmin",
    "secret_key": "minioadmin",
    "secure": False
}

POSTGRES_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "santander_stocks",
    "user": "admin",
    "password": "admin123"
}

KAFKA_CONFIG = {
    "bootstrap_servers": ["localhost:9092"],
    "topic": "stock-prices"
}
```

---

## 🔑 TOKENS E CHAVES (Para features avançadas)

### JWT Secret (src/security_advanced.py)
```python
JWT_SECRET_KEY = "santander-jwt-secret-key-2026"
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24
```

### HMAC Secret (src/security_advanced.py)
```python
HMAC_SECRET_KEY = "santander-hmac-secret-2026"
```

### Data Masking Salt (src/masking_pipeline.py)
```python
MASKING_SALT = "santander-lgpd-salt-2026"
```

---

## 🌐 ACESSOS WEB RÁPIDOS (Para Banca)

### URLs para abrir durante demonstração:
1. **MinIO Console**: http://localhost:9001
   - Ver dados Parquet em Bronze/Silver/Gold

2. **Grafana Dashboards**: http://localhost:3000
   - Dashboard: Data Quality
   - Dashboard: Pipeline Performance
   - Alertas: Configurações

3. **Prometheus Metrics**: http://localhost:9090
   - Query: `kafka_messages_consumed_total`
   - Query: `pipeline_execution_duration_seconds`

4. **Airflow DAGs**: http://localhost:8080
   - Ver 3 DAGs ativas

---

## 🐳 DOCKER COMPOSE SERVICES

### Portas mapeadas:
```yaml
kafka:           9092 (PLAINTEXT), 9094 (TLS)
zookeeper:       2181
minio:           9000 (API), 9001 (Console)
postgres:        5432
prometheus:      9090
grafana:         3000
airflow:         8080
```

### Verificar serviços rodando:
```bash
docker ps --format "table {{.Names}}\t{{.Ports}}"
```

---

## 🔐 CERTIFICADOS TLS/SSL (Kafka)

### Localização:
```
config/ssl/
├── kafka.keystore.jks       # Keystore do Kafka
├── kafka.truststore.jks     # Truststore do Kafka
├── ca-cert.pem              # Certificado CA
└── kafka_server_jaas.conf   # Configuração JAAS
```

### Senhas dos keystores:
- **Keystore password**: `kafka123`
- **Truststore password**: `kafka123`
- **Key password**: `kafka123`

### Gerar novos certificados (se necessário):
```bash
cd config/ssl
bash gerar_certificados.sh
```

---

## Dados de Teste

### Tickers usados no pipeline:
- **PETR4.SA** (Petrobras)
- **VALE3.SA** (Vale)
- **ITUB4.SA** (Itaú)
- **BBDC4.SA** (Bradesco)
- **ABEV3.SA** (Ambev)

### Volume de dados típico:
- **Mensagens Kafka**: ~61,272 registros
- **Bronze (raw)**: 1.23 MB
- **Silver (clean)**: 1.23 MB (99.95% qualidade)
- **Gold (aggregated)**: 5.88 KB (5 tickers)

---

## 🧪 COMANDOS PARA VALIDAÇÃO

### Testar conexão MinIO:
```bash
python -c "from minio import Minio; client = Minio('localhost:9000', 'minioadmin', 'minioadmin', secure=False); print('MinIO OK' if client.bucket_exists('santander-bronze') else 'Bucket não existe')"
```

### Testar conexão PostgreSQL:
```bash
python -c "import psycopg2; conn = psycopg2.connect('postgresql://admin:admin123@localhost:5432/santander_stocks'); print('PostgreSQL OK'); conn.close()"
```

### Testar conexão Kafka:
```bash
python -c "from kafka import KafkaProducer; producer = KafkaProducer(bootstrap_servers='localhost:9092'); print('Kafka OK'); producer.close()"
```

---

## Seguranca - Avisos Importantes

### Para Producao Real, MUDAR:
1. Todas as senhas (usar geradores aleatorios)
2. JWT/HMAC secrets (256 bits minimo)
3. Certificados SSL validos (Let's Encrypt, DigiCert)
4. Habilitar RBAC no Kafka com ACLs
5. Usar secrets manager (AWS, Vault)
6. Habilitar autenticacao em Prometheus/Grafana
7. Firewall rules (permitir apenas IPs necessarios)

### Checklist de Segurança:
- [ ] Trocar senha padrão do MinIO
- [ ] Trocar senha padrão do PostgreSQL
- [ ] Trocar senha padrão do Grafana
- [ ] Habilitar SSL/TLS no PostgreSQL
- [ ] Configurar ACLs no Kafka
- [ ] Rodar scanner de vulnerabilidades (Trivy, Snyk)

---

## 📝 NOTAS PARA BANCA

**Estas credenciais simples são INTENCIONAIS para:**
1. Facilitar setup em qualquer máquina
2. Evitar erros de configuração durante demonstração
3. Permitir execução rápida sem dependências externas

**Em produção real, o projeto suporta:**
- AWS Secrets Manager
- HashiCorp Vault
- Azure Key Vault
- Kubernetes Secrets
- Variáveis de ambiente encryption

**Mencionado no código em**: `src/security_advanced.py` (linha 45-60)

---

## 🔄 RESET COMPLETO (Se necessário)

Para limpar TUDO e começar do zero:

```bash
# Parar containers
docker compose down -v

# Remover imagens (opcional)
docker compose down -v --rmi all

# Limpar volumes Docker órfãos
docker volume prune -f

# Subir novamente
docker compose up -d

# Aguardar 60 segundos
# Executar pipeline
python processar_kafka_minio_refactored.py
```

---

**Última atualização**: 13/02/2026  
**Versão**: 1.0  
**Status**: Todas as credenciais validadas  
**Ambiente**: Desenvolvimento/Demonstração
