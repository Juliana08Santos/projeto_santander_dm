# 📊 GUIA COMPLETO: Grafana para Visualização de Métricas

## 🎯 O Que É?

O **Grafana** é uma plataforma de visualização que permite criar dashboards interativos em tempo real. Você verá:
- 📈 Throughput do pipeline (mensagens/segundo)
- ⏱️ Latência por camada (Bronze, Silver, Gold)
- ✅ Taxa de qualidade dos dados
- 💾 Uso de memória
-   Erros e alertas

---

## ⚙️ PASSO 1: Configuração Inicial

### 1.1. Reiniciar Docker com Grafana

```powershell
cd C:\projeto_santander_dm\config\docker

# Parar containers atuais
docker-compose down

# Iniciar com nova configuração
docker-compose up -d

# Verificar se Grafana está rodando
docker ps | grep grafana
```

**Você deve ver**:
```
santander_grafana   Up 10 seconds   0.0.0.0:3000->3000/tcp
```

### 1.2. Acessar Grafana

1. Abra o navegador
2. Acesse: **http://localhost:3000**
3. Login:
   - **Usuário**: `admin`
   - **Senha**: `admin`
4. (Opcional) Troque a senha quando solicitado

---

## 🔌 PASSO 2: Verificar Datasource Prometheus

O datasource já foi configurado automaticamente! Para verificar:

1. No Grafana, clique no **ícone de engrenagem** (⚙️) no menu lateral
2. Clique em **Data sources**
3. Você deve ver **"Prometheus"** na lista
4. Clique nele e role até o final
5. Clique em **"Save & Test"**
6. Deve aparecer: ✅ **"Data source is working"**

**Se der erro**:
- Verifique se o Prometheus está rodando: `docker ps | grep prometheus`
- Teste manualmente: http://localhost:9090

---

## 📊 PASSO 3: Visualizar Dashboards

### 3.1. Dashboard Automático

O dashboard **"Santander DM - Pipeline Overview"** já foi provisionado automaticamente!

1. No menu lateral, clique em **Dashboards** (ícone de 4 quadrados)
2. Procure a pasta **"Pipeline Monitoring"**
3. Clique em **"Santander DM - Pipeline Overview"**

### 3.2. O Que Você Verá

O dashboard tem **7 painéis**:

| Painel | O Que Mostra | Importante Para |
|--------|--------------|-----------------|
| **Pipeline Throughput** | Velocidade atual (msg/s) | Ver performance em tempo real |
| **Throughput Over Time** | Gráfico de linha histórico | Identificar picos e quedas |
| **Processing Duration** | Tempo de Bronze/Silver/Gold | Encontrar bottlenecks |
| **Data Quality Score** | % de dados válidos | Garantir qualidade |
| **Memory Usage** | RAM utilizada | Monitorar recursos |
| **Total Messages** | Total processado | Acompanhar progresso |
| **Total Errors** | Contagem de erros | Alertas de problema |

---

## 🚀 PASSO 4: Testar com Dados Reais

Vamos gerar dados e ver o dashboard atualizar em tempo real!

### 4.1. Produzir Mensagens

```powershell
# Terminal 1: Produzir dados
python demo_stress_rapida.py
```

Isso enviará **1.000 mensagens** para o Kafka.

### 4.2. Processar Pipeline

```powershell
# Terminal 2: Processar Bronze → Silver → Gold
python demos/kafka_minio_demo.py
```

### 4.3. Assistir no Grafana

1. Volte para o Grafana (http://localhost:3000)
2. Abra o dashboard **"Santander DM - Pipeline Overview"**
3. **Observe**:
   - Throughput aumentando
   - Duration de cada camada
   - Mensagens sendo processadas
   - Quality score (deve ser 100%)

O dashboard atualiza **a cada 5 segundos** automaticamente!

---

## 📈 PASSO 5: Métricas Disponíveis

Estas são as métricas que o Prometheus coleta do seu pipeline:

### Métricas de Throughput
```
pipeline_messages_processed_total    # Total de mensagens
pipeline_messages_per_second         # Taxa atual (msg/s)
```

### Métricas de Performance
```
pipeline_stage_duration_seconds{stage="bronze_processing"}
pipeline_stage_duration_seconds{stage="silver_processing"}
pipeline_stage_duration_seconds{stage="gold_processing"}
pipeline_stage_duration_seconds{stage="kafka_consume"}
```

### Métricas de Qualidade
```
pipeline_data_quality_score         # 0-1 (0-100%)
pipeline_data_quality_valid_rows
pipeline_data_quality_invalid_rows
```

### Métricas de Recursos
```
pipeline_memory_usage_bytes
pipeline_cpu_usage_percent
```

### Métricas de Erros
```
pipeline_errors_total
pipeline_errors_by_type{type="validation"}
pipeline_errors_by_type{type="processing"}
```

---

## 🎨 PASSO 6: Personalizar Dashboards

### 6.1. Adicionar Novo Painel

1. Clique em **"Add panel"** (ícone de +)
2. Clique em **"Add a new panel"**
3. Em **"Query"**, adicione uma métrica (ex: `pipeline_messages_per_second`)
4. Configure visualização (gráfico, gauge, stat, etc.)
5. Clique em **"Apply"**

### 6.2. Exemplo: Adicionar Kafka Lag

```promql
# Métrica para ver atraso no consumo
pipeline_kafka_lag_messages
```

### 6.3. Exemplo: Adicionar Taxa de Erro

```promql
# Taxa de erro nos últimos 5 minutos
rate(pipeline_errors_total[5m])
```

---

##   PASSO 7: Configurar Alertas

### 7.1. Criar Alerta de Throughput Baixo

1. Abra o painel **"Pipeline Throughput"**
2. Clique em **"Edit"**
3. Na aba **"Alert"**, clique em **"Create alert rule"**
4. Configure:
   - **Condition**: `WHEN avg() OF query(A, 5m, now) IS BELOW 10`
   - **Meaning**: Alerta se throughput < 10 msg/s por 5 minutos
5. Salve

### 7.2. Criar Alerta de Qualidade

1. Painel **"Data Quality Score"**
2. Configure alerta:
   - **Condition**: `WHEN avg() OF query(A, 5m, now) IS BELOW 0.95`
   - **Meaning**: Alerta se qualidade < 95%

---

## 🔍 PASSO 8: Troubleshooting

### Problema: Nenhuma Métrica Aparece

**Causa**: Prometheus não está coletando métricas.

**Solução**:
```powershell
# Verificar se o exporter está rodando
# Deve retornar métricas
curl http://localhost:9090/metrics

# Ver logs do pipeline
python demos/kafka_minio_demo.py
# Procure por: "Prometheus exporter rodando em http://localhost:9090/metrics"
```

### Problema: Dashboard Não Carrega

**Causa**: Arquivo JSON mal formatado ou datasource incorreto.

**Solução**:
```powershell
# Reiniciar Grafana
docker restart santander_grafana

# Ver logs
docker logs santander_grafana
```

### Problema: Grafana Não Conecta ao Prometheus

**Causa**: Prometheus não está acessível.

**Solução**:
```powershell
# Testar Prometheus manualmente
curl http://localhost:9090/api/v1/query?query=up

# Verificar rede Docker
docker network inspect streaming-network
```

---

## 📱 PASSO 9: Para a Apresentação

### 9.1. Preparar Visão Impressionante

Antes da apresentação, execute:

```powershell
# 1. Limpar dados antigos
docker-compose restart kafka prometheus grafana

# 2. Produzir dados em massa
python teste_stress_extremo.py
# Escolha opção 2 (10k mensagens)

# 3. Processar pipeline
python demos/kafka_minio_demo.py

# 4. Abrir Grafana em tela cheia
# http://localhost:3000/d/santander-pipeline/
```

### 9.2. Pontos Para Destacar

Durante apresentação:

✅ **"Aqui temos observabilidade em tempo real"**
- Mostre o throughput variando

✅ **"Identificamos bottlenecks automaticamente"**
- Aponte o gráfico de duração por camada

✅ **"Garantimos qualidade de dados"**
- Mostre quality score em 100%

✅ **"Monitoramos recursos"**
- Aponte uso de memória

✅ **"Sistema de alertas configurado"**
- Mostre os alertas configurados

---

## 🎯 RESUMO - 5 Comandos Essenciais

```powershell
# 1. Iniciar infraestrutura
docker-compose -f config/docker/docker-compose.yml up -d

# 2. Acessar Grafana
# http://localhost:3000 (admin/admin)

# 3. Produzir dados
python demo_stress_rapida.py

# 4. Processar pipeline
python demos/kafka_minio_demo.py

# 5. Ver dashboard
# http://localhost:3000/d/santander-pipeline/
```

---

## 📊 Métricas Para a Banca

**Quando perguntarem sobre observabilidade**:

> "Implementamos **Grafana + Prometheus** para monitoramento em tempo real.  
> Coletamos métricas de:
> - **Performance**: Throughput, latência por camada
> - **Qualidade**: Score de validação de dados  
> - **Recursos**: Memória, CPU
> - **Erros**: Contagem e tipos de falhas
> 
> Tudo visível em dashboards interativos com refresh automático de 5 segundos.  
> Sistema de alertas configurado para SLA < 95% de qualidade."

---

## 🚀 Próximos Passos (Melhorias)

- [ ] Adicionar mais dashboards (Kafka, MinIO)
- [ ] Configurar alertas para Slack/Email
- [ ] Criar dashboard de business metrics (top tickers, volatilidade)
- [ ] Adicionar logs centralizados (Loki)
- [ ] Tracing distribuído (Jaeger)

---

**✅ Configuração completa!**  
Agora você tem **observabilidade profissional** no seu pipeline de dados! 🎉
