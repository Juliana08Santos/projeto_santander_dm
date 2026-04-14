# 🎬 Scripts de Demonstração para Banca

Scripts para demonstrar **AO VIVO** as funcionalidades do projeto durante apresentação.

---

## 📚 DOCUMENTAÇÃO COMPLETA

### **Guias Principais:**

| Arquivo | Descrição | Quando Usar |
|---------|-----------|-------------|
| **[README.md](README.md)** | Este arquivo - visão geral dos scripts | Leitura inicial |
| **[GUIA_APRESENTACAO.md](GUIA_APRESENTACAO.md)** | Passo a passo da demonstração | Durante preparação (1 dia antes) |
| **[COLA_APRESENTACAO.md](COLA_APRESENTACAO.md)** | Comandos essenciais (IMPRIMIR!) | Ter ao lado durante apresentação |
| **[PERGUNTAS_DEMO.md](PERGUNTAS_DEMO.md)** | Respostas para perguntas da banca | Estudar antes + ter ao lado |

### **Scripts Executáveis:**

| Script | O que faz | Duração |
|--------|-----------|---------|
| `demo_latencia_observabilidade.py` | Prova latência <15s + 15+ métricas | 30s |
| `demo_metricas_prometheus.py` | Lista métricas organizadas | 10s |
| `demo_mascaramento.py` | Demonstra 7 técnicas LGPD | 15s |
| `../scripts/run/demo_completo_banca.ps1` | Wrapper PowerShell (recomendado) | 30s |

---

## 📋 Scripts Disponíveis

### 1. **Demo Completo (RECOMENDADO) ⭐**

**Arquivo:** `demo_completo_banca.ps1` (PowerShell wrapper)

**O que demonstra:**
- ✅ Latência end-to-end < 15 segundos (near real-time)
- ✅ Observabilidade completa com 15+ métricas

**Como executar:**
```powershell
.\scripts\run\demo_completo_banca.ps1
```

**Duração:** ~30 segundos

**Output:**
- Verifica ambiente (Docker, Kafka, Prometheus)
- Produz 10 mensagens no Kafka
- Processa pipeline completo (Bronze → Silver → Gold)
- Calcula latência total
- Conta métricas expostas no Prometheus
- Exibe resumo visual com cores (✓ = sucesso)

**Usar quando:**
- Precisa provar latência < 15s
- Quer mostrar quantidade de métricas (15+)
- Demonstração rápida e impactante

---

### 2. **Demo Latência e Observabilidade**

**Arquivo:** `demo_latencia_observabilidade.py` (Python puro)

**O que demonstra:**
- ✅ Latência end-to-end medida com precisão
- ✅ Métricas Prometheus categorizadas (counters, gauges, histograms)
- ✅ Verificação de Grafana

**Como executar:**
```powershell
python demos\demo_latencia_observabilidade.py
```

**Duração:** ~30 segundos

**Output:**
```
==================================================================
  RESULTADO: LATÊNCIA END-TO-END
==================================================================

  Tempo total: 4.87 segundos

  ✓ LATÊNCIA < 15 SEGUNDOS (near real-time) ✓
  ✓ META ATINGIDA! ✓

==================================================================
  VERIFICAÇÃO: OBSERVABILIDADE
==================================================================

  [✓] Métricas expostas: 18 (meta: ≥15)
  ✓ OBSERVABILIDADE COMPLETA! ✓
```

**Usar quando:**
- Quer controle total do processo
- Precisa explicar cada etapa manualmente
- Banca faz perguntas durante execução

---

### 3. **Demo Métricas Prometheus**

**Arquivo:** `demo_metricas_prometheus.py`

**O que demonstra:**
- ✅ Todas as métricas expostas organizadas por categoria
- ✅ Descrição de cada métrica
- ✅ Valores atuais

**Como executar:**
```powershell
python demos\demo_metricas_prometheus.py
```

**Duração:** ~10 segundos

**Output:**
```
==================================================================
  MÉTRICAS PROMETHEUS - 2026-02-22 14:32:15
==================================================================

┌─ Contadores (Counters) (6 métricas)
│
├─ pipeline_records_processed_total
│  Descrição: Total de registros processados por camada
│  Valores:
│    • {layer="bronze"} = 164515
│    • {layer="silver"} = 111054
│    • {layer="gold"} = 25
│
├─ kafka_messages_consumed_total
│  Descrição: Total de mensagens consumidas do Kafka
│  Valores:
│    • 164515
...

Total de métricas únicas: 18
✓ META ATINGIDA: 18 ≥ 15 métricas
```

**Usar quando:**
- Banca pede para ver métricas detalhadas
- Quer mostrar organização (counters, gauges, histograms)
- Complemento após demo principal

---

### 4. **Demo Mascaramento LGPD**

**Arquivo:** `demo_mascaramento.py` (já existente)

**O que demonstra:**
- ✅ 7 técnicas de mascaramento LGPD
- ✅ Exemplos práticos antes/depois

**Como executar:**
```powershell
python demos\demo_mascaramento.py
```

**Duração:** ~15 segundos

**Output:**
```
[1/7] Hash SHA-256 (Irreversível)
  Original CPF:  123.456.789-00
  Hashed CPF:    9bd3a382f7d4e33c1098b0e4e7f4033d...

[2/7] Tokenização (Reversível)
  Original Conta: ACC123456
  Token:          TKN89A3F2D1
  Detokenizado:   ACC123456 ✓
...
```

**Usar quando:**
- Seção "Segurança e Mascaramento" do roteiro
- Banca pergunta sobre LGPD
- Quer provar conformidade

---

## 🎯 Fluxo Recomendado para Apresentação

### **Cenário 1: Apresentação Completa (1h30)**

```
┌─────────────────────────────────────────────────────────┐
│ Seção do Roteiro              │ Demo a Executar         │
├───────────────────────────────┼─────────────────────────┤
│ 1. Introdução                 │ (apenas slides)         │
│ 2. Extração e Ingestão        │ Kafka consumer output   │
│ 3. Armazenamento              │ MinIO web UI            │
│ 4. Observabilidade            │ demo_completo_banca.ps1 │ ⭐
│ 5. Segurança e Mascaramento   │ demo_mascaramento.py    │
│ 6. Arquitetura de Dados       │ (diagramas)             │
│ 7. Escalabilidade             │ (métricas de testes)    │
└─────────────────────────────────────────────────────────┘
```

### **Cenário 2: Demo Rápida (15 min)**

Se a banca pedir uma demonstração rápida no início:

```powershell
# 1. Demo principal (30s)
.\scripts\run\demo_completo_banca.ps1

# 2. Abrir Grafana (10s)
# Navegador: http://localhost:3000

# 3. Mostrar MinIO (10s)
# Navegador: http://localhost:9001

# 4. Argumento final:
"Como podem ver: latência <15s ✓, 15+ métricas ✓, dados no Data Lake ✓"
```

---

## ⚠️ Pré-requisitos

Antes de executar qualquer demo:

### **1. Docker rodando**
```powershell
# Verificar
docker ps

# Se não estiver rodando:
cd config\docker
docker-compose up -d
cd ..\..
```

### **2. Ambiente virtual ativado**
```powershell
# Ativar
.\.venv\Scripts\Activate.ps1

# Verificar
python --version  # Deve ser 3.9+
```

### **3. Prometheus Exporter rodando (opcional)**
```powershell
# O demo inicia automaticamente se não estiver rodando
# Mas para iniciar manualmente:
python src\observability\prometheus_exporter.py
```

### **4. Validação completa**
```powershell
# Comando único que verifica tudo
.\validar_setup.ps1
```

---

## 🐛 Troubleshooting

### **Erro: "Kafka não está acessível"**

**Solução:**
```powershell
cd config\docker
docker-compose restart kafka zookeeper
Start-Sleep -Seconds 30  # Aguardar inicialização
cd ..\..
```

### **Erro: "Prometheus Exporter não está rodando"**

**Solução:**
```powershell
# Terminal separado
python src\observability\prometheus_exporter.py

# Ou deixar o demo iniciar automaticamente
```

### **Erro: "ModuleNotFoundError: kafka/minio/requests"**

**Solução:**
```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### **Latência > 15 segundos**

**Possíveis causas:**
- I/O lento (disco/rede)
- Docker com poucos recursos (aumentar CPU/RAM no Docker Desktop)
- MinIO sobrecarregado (muitos arquivos)

**Solução:**
```powershell
# Aumentar recursos Docker:
# Docker Desktop → Settings → Resources
# CPU: 4 cores
# Memory: 8 GB

# Limpar buckets MinIO
python scripts\maintenance\clean_minio.py
```

---

## 📊 Métricas Esperadas

### **Latência End-to-End**

| Cenário | Mensagens | Latência Esperada | Status |
|---------|-----------|-------------------|--------|
| Demo (10 msgs) | 10 | 4-8 segundos | ✅ <15s |
| Leve (100 msgs) | 100 | 6-10 segundos | ✅ <15s |
| Médio (1k msgs) | 1.000 | 10-14 segundos | ✅ <15s |
| Pesado (10k msgs) | 10.000 | 25-40 segundos | ⚠️ >15s (batch) |

**Nota:** Para >1k mensagens, latência aumenta (não é mais "real-time" individual, mas batch eficiente).

### **Observabilidade**

| Métrica | Valor Esperado | Verificação |
|---------|----------------|-------------|
| Total de métricas | ≥15 | ✅ Deve mostrar 15+ |
| Contadores (counters) | 5-8 | Records, errors, messages |
| Gauges | 5-8 | Throughput, quality, memory |
| Histogramas | 3-5 | Latências, durations |

---

## 🎤 Frases-Chave para Banca

Durante a demo, use estas frases:

### **Ao executar demo_completo_banca.ps1:**

> *"Vou demonstrar **AO VIVO** que o sistema tem latência < 15 segundos e mais de 15 métricas em tempo real."*

### **Quando mostrar resultado (latência <15s):**

> *"Como podem ver, a latência end-to-end foi de **4.87 segundos** - muito abaixo dos 15 segundos prometidos. Isso prova que o sistema é **near real-time**."*

### **Quando mostrar métricas (18 encontradas):**

> *"O Prometheus está expondo **18 métricas únicas** - superando a meta de 15+. Isso garante **observabilidade completa**: consigo monitorar throughput, qualidade, latências, erros e recursos em tempo real."*

### **Ao abrir Grafana:**

> *"Todas essas métricas estão **visíveis graficamente no Grafana**, atualizando a cada 5 segundos. Vejam os 7 painéis que implementei..."*

---

## 📝 Checklist Pré-Demo (1 minuto antes)

- [ ] Docker rodando (`docker ps`)
- [ ] Kafka acessível (porta 9092)
- [ ] MinIO acessível (porta 9000, 9001)
- [ ] Prometheus acessível (porta 9090)
- [ ] Grafana acessível (porta 3000)
- [ ] Ambiente virtual ativado
- [ ] Script `demo_completo_banca.ps1` testado previamente
- [ ] Navegador com abas abertas (Grafana, MinIO, Prometheus)
- [ ] Terminal maximizado (fonte legível)
- [ ] Compartilhamento de tela testado

**Comando único:**
```powershell
.\validar_setup.ps1  # Verifica tudo de uma vez
```

---

## 🚀 Bonus: Demo Extrema (Impacto Máximo)

Se quiser impressionar ainda mais:

```powershell
# 1. Demo completo
.\scripts\run\demo_completo_banca.ps1

# 2. Enquanto pipeline processa, abra SIMULTANEAMENTE:
# - Terminal 1: python demos\demo_metricas_prometheus.py
# - Navegador 1: http://localhost:3000 (Grafana ao vivo)
# - Navegador 2: http://localhost:9001 (MinIO com arquivos)
# - Navegador 3: http://localhost:8000/metrics (métricas raw)

# 3. Argumente:
"Vejam: dados fluindo em TEMPO REAL em 4 interfaces diferentes.
 Isso é observabilidade completa - zero pontos cegos!"
```

---

**BOA SORTE NA APRESENTAÇÃO! 🎯**
