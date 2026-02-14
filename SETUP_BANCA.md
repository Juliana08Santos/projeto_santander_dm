# GUIA DE EXECUCAO PARA BANCA - ACADEMIA SANTANDER

## Objetivo
Garantir que qualquer pessoa da banca consiga rodar o projeto end-to-end em menos de 10 minutos, sem complicacoes.

---

## Pre-requisitos (verificar antes de comecar)

### 1. Software Necessario
- Docker Desktop 4.25+ (com Docker Compose v2)
  - Download: https://www.docker.com/products/docker-desktop
  - Verificar: `docker --version` (deve mostrar 24.0+)
  - Verificar: `docker compose version` (deve mostrar 2.20+)

- Python 3.11+
  - Download: https://www.python.org/downloads/
  - Verificar: `python --version` (deve mostrar 3.11+)

- Git 2.40+
  - Download: https://git-scm.com/downloads
  - Verificar: `git --version`

### 2. Hardware Minimo
- RAM: 8 GB (recomendado 16 GB)
- Disco: 20 GB livres
- CPU: 4 cores recomendado

### 3. Portas que vao ser usadas
O projeto usa essas portas (precisa estar livres):\n- 9092: Kafka PLAINTEXT
- 9094: Kafka TLS/SSL
- 2181: Zookeeper
- 9000: MinIO API
- 9001: MinIO Console
- 5432: PostgreSQL
- 9090: Prometheus
- 3000: Grafana
- 8080: Airflow

Verificar se as portas estao livres (Windows PowerShell):
```powershell
netstat -an | findstr "9092 9000 5432 9090 3000 8080"
```
Se aparecer algo, a porta esta ocupada. Pare o servico antes de continuar.

---

## Instalacao Rapida (3 comandos)

### Passo 1: Clonar o repositorio
```bash
git clone https://github.com/SEU_USUARIO/projeto_santander_dm.git
cd projeto_santander_dm
```

### Passo 2: Instalar dependencias Python
```bash
# Windows
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# Linux/Mac
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Passo 3: Subir infraestrutura
```bash
docker compose up -d
```

Aguardar cerca de 1 minuto para todos os containers iniciarem.

---

## Validar se esta tudo funcionando

Execute este comando:

```bash
python scripts/testing/validar_ambiente.py
```

Saida esperada:
```
[OK] Docker: OK
[OK] Python 3.11+: OK
[OK] Kafka: OK
[OK] MinIO: OK
[OK] PostgreSQL: OK
[OK] Prometheus: OK
[OK] Grafana: OK
[OK] Airflow: OK

[OK] Ambiente valido! Pode prosseguir.
```

Se aparecer algum [ERRO], siga as instrucoes na tela.

---

## EXECUÇÃO DO PIPELINE END-TO-END

### Opção A: Execução Completa (Recomendada)
```bash
python processar_kafka_minio_refactored.py
```

**Tempo de execução:** ~20 segundos  
**Saída esperada:**
```
======================================================================
  PIPELINE KAFKA → MINIO (BRONZE → SILVER → GOLD)
======================================================================

[1/6] Conectando à infraestrutura...
[2/6] Consumindo mensagens do Kafka...
[OK] Total: 61,272 mensagens em 15s
[3/6] Camada Bronze (raw)...
[OK] Bronze: s3://santander-bronze/bronze/dt=YYYY-MM-DD/raw_data.parquet
[4/6] Camada Silver (clean)...
[OK] Silver: s3://santander-silver/silver/dt=YYYY-MM-DD/clean_data.parquet
   Quality: 99.95%
[5/6] Camada Gold (aggregated)...
[OK] Gold: s3://santander-gold/gold/dt=YYYY-MM-DD/volatility.parquet
[6/6] Resumo final...

[DADOS] Total processado: 61,272 registros
[OK] Dados válidos: 61,242 (99.95%)
```

### Opção B: Testes End-to-End (Validação Completa)
```bash
python test_e2e_completo.py
```

**Tempo de execução:** ~15 segundos  
**Saída esperada:**
```
======================================================================
[DADOS] RELATÓRIO FINAL - TESTE END-TO-END
======================================================================

Total de validações individuais: 54
[OK] Validações passadas: 54
[ERRO] Validações falhadas: 0
Taxa de sucesso (validações): 100.0%

[OK] SISTEMA APROVADO PARA PRODUÇÃO
```

---

## ACESSAR INTERFACES WEB

Após subir os containers, acesse:

| Serviço | URL | Usuário | Senha |
|---------|-----|---------|-------|
| **MinIO Console** | http://localhost:9001 | minioadmin | minioadmin |
| **Grafana** | http://localhost:3000 | admin | admin |
| **Prometheus** | http://localhost:9090 | - | - |
| **Airflow** | http://localhost:8080 | airflow | airflow |

### Validar no MinIO:
1. Acesse http://localhost:9001
2. Login: `minioadmin` / `minioadmin`
3. Clique em "Browse" → "santander-bronze"
4. Verifique o arquivo `bronze/dt=YYYY-MM-DD/raw_data.parquet`

### Validar no Grafana:
1. Acesse http://localhost:3000
2. Login: `admin` / `admin`
3. Vá em Dashboards → "Data Quality Dashboard"
4. Verifique métricas de throughput e qualidade

---

## CREDENCIAIS PADRÃO (Todas as senhas)

### Docker Services:
- **Kafka**: Sem autenticação (porta 9092), SASL no 9094 (admin/admin-secret)
- **Zookeeper**: Sem autenticação
- **MinIO**: minioadmin / minioadmin
- **PostgreSQL**: admin / admin123 (base: santander_stocks)
- **Grafana**: admin / admin
- **Prometheus**: Sem autenticação
- **Airflow**: airflow / airflow

### Arquivos de Configuração:
- `.env` (se necessário): Todas as variáveis estão no `docker-compose.yml`
- `config.py`: Credenciais hardcoded para simplificar (ambiente de desenvolvimento)

---

## TROUBLESHOOTING (Problemas Comuns)

### 1. Docker não sobe containers
**Erro:** `Cannot connect to Docker daemon`
- **Solução**: Abra Docker Desktop e aguarde iniciar completamente

### 2. Porta 9092 já está em uso
**Erro:** `Bind for 0.0.0.0:9092 failed: port is already allocated`
- **Solução Windows**: 
  ```powershell
  netstat -ano | findstr :9092
  taskkill /PID <PID_NUMBER> /F
  ```

### 3. Kafka não conecta
**Erro:** `NoBrokersAvailable`
- **Solução**: Aguardar 60s para Kafka iniciar completamente
- **Verificar**: `docker logs kafka` → deve mostrar "started (kafka.server.KafkaServer)"

### 4. Python module not found
**Erro:** `ModuleNotFoundError: No module named 'kafka'`
- **Solução**: 
  ```bash
  pip install -r requirements.txt --force-reinstall
  ```

### 5. MinIO sem dados
**Problema**: Buckets vazios após executar pipeline
- **Solução**: Executar novamente `python processar_kafka_minio_refactored.py`
- **Verificar**: Kafka deve ter mensagens → `docker logs kafka | grep "stock-prices"`

### 6. Containers param de responder
**Sintoma**: Tudo lento ou travado
- **Solução**: Reiniciar tudo:
  ```bash
  docker compose down
  docker compose up -d
  # Aguardar 60s
  python processar_kafka_minio_refactored.py
  ```

---

## DEMONSTRAÇÃO GUIADA (Durante Apresentação)

### ROTEIRO DE 5 MINUTOS:

**Minuto 1-2: Validar ambiente**
```bash
docker ps  # Mostrar 9 containers rodando
python scripts/testing/validar_ambiente.py  # Tudo [OK]
```

**Minuto 2-3: Executar pipeline**
```bash
python processar_kafka_minio_refactored.py
# Mostrar saída: 61k mensagens → Bronze → Silver → Gold
```

**Minuto 3-4: Mostrar dados no MinIO**
- Abrir http://localhost:9001
- Mostrar arquivo Parquet em santander-bronze, silver, gold

**Minuto 4-5: Mostrar métricas no Grafana**
- Abrir http://localhost:3000
- Mostrar dashboard com throughput, latência, qualidade

---

## LIMPAR AMBIENTE (Após Apresentação)

```bash
# Parar e remover containers
docker compose down

# Remover volumes (limpar dados)
docker compose down -v

# Desativar ambiente Python
deactivate
```

---

## ARQUITETURA VISUAL

```
Yahoo Finance API
       ↓
   [Kafka Producer] (src/kafka_producer.py)
       ↓
   Apache Kafka (porta 9092)
       ↓
   [Kafka Consumer] (src/pipeline/kafka_client.py)
       ↓
─────────────────────────────────────────────
   MEDALLION ARCHITECTURE
─────────────────────────────────────────────
       ↓
   [Bronze] Raw Data → MinIO (Parquet 1.2MB)
       ↓
   [Silver] Cleaned → Quality 99.95%
       ↓
   [Gold] Aggregated → Top 5 Tickers
       ↓
   PostgreSQL + TimescaleDB
       ↓
   Grafana Dashboards + Alertas
```

---

## ESPECIFICAÇÕES TÉCNICAS

### Versões Exatas (requirements.txt):
```
kafka-python==2.3.0
pandas==2.0.3
pyarrow==12.0.1
minio==7.1.15
psycopg2-binary==2.9.9
prometheus-client==0.17.1
pyyaml==6.0.1
requests==2.31.0
```

### Containers Docker (docker-compose.yml):
- Kafka: confluentinc/cp-kafka:7.5.0
- Zookeeper: confluentinc/cp-zookeeper:7.5.0
- MinIO: minio/minio:latest (RELEASE.2024)
- PostgreSQL: timescale/timescaledb:2.25.0-pg15
- Prometheus: prom/prometheus:v2.45.0
- Grafana: grafana/grafana:10.0.0
- Airflow: apache/airflow:2.8.0

### Performance Esperada:
- Throughput: 4,000-5,000 msgs/segundo
- Latência média: <50ms
- Processamento E2E: 15-25 segundos (61k mensagens)
- Uso de memória: ~150 MB Python + 6 GB Docker
- Qualidade de dados: 99.95%

---

## CONTATO/SUPORTE DURANTE APRESENTAÇÃO

Se houver qualquer problema durante a execução na banca:

1. **Verificar logs**: `docker logs <nome_container>`
2. **Reiniciar serviço**: `docker restart <nome_container>`
3. **Executar validação**: `python scripts/testing/validar_ambiente.py`

**Todos os comandos estão documentados neste guia.**

---

## CHECKLIST PRÉ-APRESENTAÇÃO

- [ ] Docker Desktop rodando
- [ ] Python 3.11+ instalado
- [ ] Repositório clonado
- [ ] `pip install -r requirements.txt` executado
- [ ] `docker compose up -d` executado (aguardar 60s)
- [ ] `python scripts/testing/validar_ambiente.py` → tudo [OK]
- [ ] `python test_e2e_completo.py` → 54/54 validações OK
- [ ] MinIO acessível: http://localhost:9001
- [ ] Grafana acessível: http://localhost:3000
- [ ] Pipeline executa: `python processar_kafka_minio_refactored.py`

Se todos os itens estao OK, o projeto esta pronto para demonstracao!

---

Data do Guia: 13/02/2026  
Versao: 1.0  
**Autor**: Academia Santander - Desafio Engenharia de Dados  
**Tempo estimado de setup**: 10 minutos  
**Tempo estimado de demonstração**: 5 minutos
