# EXECUTAR DEMONSTRACAO - COMANDOS PARA BANCA

## Este arquivo documenta todos os comandos para rodar o projeto

---

## OPCAO 1: Demonstracao Automatica (mais facil)

Um unico comando que faz tudo:

```bash
python setup_automatico.py && python processar_kafka_minio_refactored.py && python test_e2e_completo.py
```

O que ele faz:
1. Valida ambiente (Docker, Python)
2. Instala dependencias
3. Sobe 9 containers Docker
4. Aguarda servicos iniciarem
5. Executa pipeline completo (61k mensagens)
6. Roda testes E2E (54 validacoes)

Tempo total: 7-10 minutos

---

## OPCAO 2: Passo a Passo Manual

### Passo 1: Validar pre-requisitos
```bash
# Verificar Docker
docker --version
# Deve mostrar: Docker version 24.0+ ou superior

# Verificar Python
python --version
# Deve mostrar: Python 3.11+ ou superior

# Verificar se Docker esta rodando
docker ps
# Nao deve dar erro
```

Se algum comando falhar, instale o software:
- Docker: https://www.docker.com/products/docker-desktop
- Python: https://www.python.org/downloads/

---

### PASSO 2: Instalar Dependências Python
```bash
# Criar ambiente virtual (recomendado)
python -m venv .venv

# Ativar ambiente virtual
# Windows PowerShell:
.venv\Scripts\activate

# Windows CMD:
.venv\Scripts\activate.bat

# Linux/Mac:
source .venv/bin/activate

# Instalar pacotes
pip install -r requirements.txt
```

**Tempo**: 2-3 minutos  
**Saída esperada**: Sem erros, "Successfully installed kafka-python pandas..."

---

### PASSO 3: Subir Infraestrutura Docker
```bash
# Subir todos os containers em background
docker compose up -d

# Verificar containers rodando
docker ps
```

**Containers esperados (9 no total):**
- kafka
- zookeeper
- minio
- postgres
- prometheus
- grafana
- airflow-webserver
- airflow-scheduler
- postgres-airflow

**Tempo**: 1-2 minutos para containers subirem  
**IMPORTANTE**: Aguardar 60 segundos antes de continuar (serviços precisam inicializar)

---

### PASSO 4: Validar Ambiente
```bash
# Executar script de validação
python scripts/testing/validar_ambiente.py
```

**Saída esperada:**
```
[OK] Docker: OK
[OK] Python 3.11+: OK
[OK] Kafka: OK
[OK] MinIO: OK
[OK] PostgreSQL: OK
[OK] Prometheus: OK
[OK] Grafana: OK

[OK] Ambiente válido! Pode prosseguir com a execução.
```

**Se aparecer [ERRO]**: Consulte seção "Troubleshooting" no final deste arquivo

---

### PASSO 5: Executar Pipeline Completo
```bash
# Executar processamento Bronze → Silver → Gold
python processar_kafka_minio_refactored.py
```

**Tempo**: 15-25 segundos  
**Saída esperada:**
```
======================================================================
  PIPELINE KAFKA → MINIO (BRONZE → SILVER → GOLD)
======================================================================

[1/6] Conectando à infraestrutura...
[2/6] Consumindo mensagens do Kafka...
[OK] Total: 61,272 mensagens em 15s

[3/6] Camada Bronze (raw)...
[OK] Bronze: s3://santander-bronze/bronze/dt=2026-02-13/raw_data.parquet
   Rows: 61,272, Size: 1233.58 KB

[4/6] Camada Silver (clean)...
[OK] Silver: s3://santander-silver/silver/dt=2026-02-13/clean_data.parquet
   Rows: 61,242, Size: 1232.75 KB
   Quality: 99.95%

[5/6] Camada Gold (aggregated)...
[OK] Gold: s3://santander-gold/gold/dt=2026-02-13/volatility.parquet
   Tickers: 5, Size: 5.88 KB

[6/6] Resumo final...

[DADOS] Total processado: 61,272 registros
[OK] Dados válidos: 61,242 (99.95%)

[STORAGE] Storage MinIO:
   Bronze: 1233.58 KB
   Silver: 1232.75 KB
   Gold:   5.88 KB
   Total:  2472.21 KB

[DESTAQUE] TOP 3 Voláteis:
   1. VALE3.SA: 19.96% (média R$ 30.87)
   2. PETR4.SA: 9.74% (média R$ 30.32)
   3. ITUB4.SA: 9.47% (média R$ 30.45)
```

Se você viu essa saída, o pipeline está funcionando perfeitamente!

---

### PASSO 6: Executar Testes End-to-End
```bash
# Executar suite completa de testes
python test_e2e_completo.py
```

**Tempo**: 15-20 segundos  
**Saída esperada:**
```
======================================================================
[DADOS] RELATÓRIO FINAL - TESTE END-TO-END
======================================================================

Estatísticas:
  Total de categorias testadas: 11 (11 passaram)
  Total de validações individuais: 54
  [OK] Validações passadas: 54
  [ERRO] Validações falhadas: 0
   Taxa de sucesso (validações): 100.0%

Resumo por categoria:
  [OK] OK - Containers Docker (7/7)
  [OK] OK - Kafka Básico (PLAINTEXT) (2/2)
  [OK] OK - Kafka TLS/SSL (8/8)
  [OK] OK - MinIO Storage (6/6)
  [OK] OK - PostgreSQL + TimescaleDB (2/2)
  [OK] OK - Prometheus (3/3)
  [OK] OK - Grafana (2/2)
  [OK] OK - Sistema de Alertas (8/8)
  [OK] OK - Airflow DAGs (5/5)
  [OK] OK - Pipeline End-to-End (4/4)
  [OK] OK - Recursos de Segurança (7/7)

[OK] SISTEMA APROVADO PARA PRODUÇÃO
Todas as implementações validadas com sucesso!
```

Se você viu "100.0% success", TODOS os requisitos estão funcionando!

---

## PASSO 7: Acessar Interfaces Web

Abra seu navegador e acesse:

### MinIO (Visualizar dados Parquet)
- **URL**: http://localhost:9001
- **Login**: minioadmin
- **Senha**: minioadmin
- **O que fazer**: 
  1. Clique em "Browse"
  2. Clique em "santander-bronze"
  3. Navegue até: bronze → dt=2026-02-13
  4. Você verá o arquivo `raw_data.parquet` (1.2 MB)
  5. Repita para "santander-silver" e "santander-gold"

### Grafana (Visualizar métricas e dashboards)
- **URL**: http://localhost:3000
- **Login**: admin
- **Senha**: admin (vai pedir para trocar, pode pular)
- **O que fazer**:
  1. Menu lateral → Dashboards
  2. Clique em "Data Quality Dashboard"
  3. Veja gráficos de throughput, latência, qualidade

### Prometheus (Métricas raw)
- **URL**: http://localhost:9090
- **Sem login necessário**
- **O que fazer**:
  1. Na query box, digite: `kafka_messages_consumed_total`
  2. Clique em "Execute"
  3. Veja métricas do Kafka

### Airflow (Orquestração de DAGs)
- **URL**: http://localhost:8080
- **Login**: airflow
- **Senha**: airflow
- **O que fazer**:
  1. Você verá 3 DAGs listadas
  2. Todas devem estar com status "Active"
  3. daily_aggregation, data_quality_check, backup_to_minio

---

## TROUBLESHOOTING (Problemas Comuns)

### Problema 1: "Docker daemon is not running"
**Solução**:
1. Abra Docker Desktop
2. Aguarde até ver o ícone verde "Running"
3. Execute novamente: `docker ps`

---

### Problema 2: "Port 9092 is already in use"
**Solução Windows**:
```powershell
# Encontrar processo usando a porta
netstat -ano | findstr :9092

# Matar processo (substitua PID pelo número encontrado)
taskkill /PID <PID_NUMBER> /F

# Reiniciar containers
docker compose down
docker compose up -d
```

**Solução Linux/Mac**:
```bash
# Encontrar e matar processo
lsof -ti:9092 | xargs kill -9

# Reiniciar containers
docker compose down && docker compose up -d
```

---

### Problema 3: "ModuleNotFoundError: No module named 'kafka'"
**Solução**:
```bash
# Reinstalar dependências
pip install -r requirements.txt --force-reinstall

# Verificar instalação
pip list | grep kafka
# Deve mostrar: kafka-python 2.3.0
```

---

### Problema 4: Containers não iniciam
**Solução**:
```bash
# Ver logs de erro
docker compose logs

# Recriar containers do zero
docker compose down -v
docker compose up -d --force-recreate

# Aguardar 60 segundos
# Executar validação novamente
python scripts/testing/validar_ambiente.py
```

---

### Problema 5: Pipeline executa mas MinIO vazio
**Solução**:
1. Verificar se Kafka tem mensagens:
   ```bash
   docker logs kafka | grep "stock-prices"
   ```
2. Se não tiver mensagens, popular Kafka:
   ```bash
   python src/kafka_producer.py
   ```
3. Executar pipeline novamente:
   ```bash
   python processar_kafka_minio_refactored.py
   ```

---

## LIMPAR AMBIENTE (Após uso)

```bash
# Parar todos os containers
docker compose down

# Parar E remover volumes (limpar dados)
docker compose down -v

# Desativar ambiente Python
deactivate
```

---

## COMANDOS ÚTEIS PARA DEMONSTRAÇÃO

### Ver logs em tempo real de um container:
```bash
docker logs -f kafka       # Kafka
docker logs -f minio       # MinIO
docker logs -f postgres    # PostgreSQL
```

### Verificar saúde dos containers:
```bash
docker ps --format "table {{.Names}}\t{{.Status}}"
```

### Verificar uso de recursos:
```bash
docker stats --no-stream
```

### Reiniciar apenas um container:
```bash
docker restart kafka
docker restart minio
docker restart postgres
```

---

## RESUMO PARA BANCA

**Para executar tudo de uma vez:**
```bash
python setup_automatico.py && python processar_kafka_minio_refactored.py && python test_e2e_completo.py
```

**Para executar passo a passo:**
1. `docker compose up -d` (aguardar 60s)
2. `python processar_kafka_minio_refactored.py`
3. `python test_e2e_completo.py`
4. Abrir http://localhost:9001 e http://localhost:3000

Resultado esperado:
- 61,272 mensagens processadas
- 99.95% qualidade de dados
- 54/54 testes passando (100%)
- Dados visíveis no MinIO
- Métricas no Grafana

Tempo total: 10 minutos

---

Ultima atualizacao: 13/02/2026  
Versao: 1.0  
Status: Testado e validado
