# 🚀 Cloud Deploy - Quick Start

## **2 Opções de Deploy Gratuito**

### **Opção 1: Cron Jobs (RECOMENDADO) ⭐**
```bash
# Usa: pipeline_single_run.py
# Executa: A cada 3 minutos (horário configurável)
# Consumo free tier: ~7% (320 min/mês de 750h)
# Setup: render.yaml já configurado

✅ VANTAGENS:
- Economiza MUITO do free tier Render
- Perfeito para jobs agendados (Seg-Sex, 9h-17h)
- Não precisa keepalive externo
- Logs separados por execução

❌ DESVANTAGENS:
- Não roda 24/7 contínuo (mas pode agendar para isso)
- Cada execução inicia "frio" (~10s startup)
```

**Deploy:**
1. Push `render.yaml` para GitHub
2. Render Dashboard → New Blueprint → Connect repo
3. Adicionar env vars (veja DEPLOY_CLOUD.md)
4. Deploy automático!

---

### **Opção 2: Always-On com Keepalive**
```bash
# Usa: pipeline_cloud_keepalive.py
# Executa: 24/7 continuamente
# Consumo free tier: ~100% (roda sempre ligado)
# Setup: Precisa UptimeRobot (grátis)

✅ VANTAGENS:
- Pipeline roda em loop contínuo (sem "cold starts")
- Latência menor entre ciclos
- Endpoint HTTP para integração (/health, /status, /metrics)

❌ DESVANTAGENS:
- Usa TODO free tier Render (750h/mês = 24/7 exato)
- Precisa UptimeRobot para pingar a cada 5min
- Se Render dormir, demora 30-60s para acordar
```

**Deploy:**
1. Descomentar seção `type: web` no render.yaml
2. Push para GitHub → Deploy
3. Cadastrar em https://uptimerobot.com
4. Adicionar monitor: https://seu-app.onrender.com/health (5min)

---

## **Qual escolher?**

### **Se seu caso é:**
| Cenário | Opção Recomendada |
|---------|-------------------|
| **Apresentação da banca** | Opção 1 (Cron) |
| **MVP para validar conceito** | Opção 1 (Cron) |
| **Quer economizar free tier** | Opção 1 (Cron) |
| **Precisa latência baixa** | Opção 2 (Always-On) |
| **Quer endpoint HTTP** | Opção 2 (Always-On) |
| **Quer rodar APENAS horário comercial** | Opção 1 (Cron com schedule) |
| **Quer rodar 24/7** | Opção 2 (Always-On) OU Opção 1 (schedule "*/3 * * * *") |

**Recomendação geral:** Comece com **Opção 1** (mais simples, economiza free tier)

---

## **Documentação Completa**

📖 **[DEPLOY_CLOUD.md](DEPLOY_CLOUD.md)** - Guia passo-a-passo detalhado (1h30min)

**Contém:**
- ✅ Cadastro em todos serviços (Upstash, R2, Grafana, Render)
- ✅ Configuração passo-a-passo com screenshots textuais
- ✅ Testes locais antes de deploy
- ✅ Troubleshooting completo
- ✅ Monitoramento e alertas
- ✅ Script para apresentação da banca

---

## **Arquivos Criados**

```
projeto_santander_dm/
├── pipeline_single_run.py         # ⭐ Opção 1: Cron Jobs
├── pipeline_cloud_keepalive.py    # Opção 2: Always-On
├── render.yaml                     # Config Render (já pronto!)
├── .env.cloud.template             # Template credenciais
├── DEPLOY_CLOUD.md                 # Guia completo
├── requirements.txt                # Dependências (com Flask)
└── README_CLOUD.md                 # Este arquivo
```

---

## **Quick Deploy (10 comandos)**

```bash
# 1. Criar .env.cloud com suas credenciais
cp .env.cloud.template .env.cloud
code .env.cloud  # Preencher

# 2. Testar localmente
$env:ENVIRONMENT="cloud"
python pipeline_single_run.py

# 3. Push para GitHub
git add .
git commit -m "feat: cloud deployment ready"
git push origin main

# 4. Render: New Blueprint → seu repositório → Deploy

# 5. Adicionar env vars no Render Dashboard

# 6. Ver logs: Dashboard → Logs

# 7. Validar: Upstash Console (ver mensagens)

# 8. Validar: Cloudflare R2 (ver arquivos)

# 9. Validar: Grafana Cloud (ver métricas)

# 10. ✅ PRONTO! Pipeline em cloud 24/7!
```

---

## **Free Tier Limits**

| Serviço | Limite | Uso Real | Margem |
|---------|--------|----------|--------|
| Upstash Kafka | 10k msgs/dia | 1,920 msgs/dia | 19% ✅ |
| Cloudflare R2 | 10 GB | 300 MB/mês | 3% ✅ |
| Grafana Cloud | 10k métricas | 15 métricas | 0.15% ✅ |
| Render Cron | 750h/mês | 320 min/mês | 7% ✅ |
| Render Always-On | 750h/mês | 750h/mês | 100%   |

**Opção 1 (Cron):** Usa **7%** do free tier → Sobra 93%! 🎉  
**Opção 2 (Always-On):** Usa **100%** do free tier → Na margem  

---

## **Custos se Escalar (referência)**

| Serviço | Free → | Pago (primeiro tier) |
|---------|-------|---------------------|
| Upstash | 10k msgs/dia | $10/mês = 100k msgs/dia |
| Cloudflare R2 | 10 GB | $0.015/GB/mês = $1.50 por 100GB |
| Grafana Cloud | 10k métricas | $49/mês = 1M métricas |
| Render | 750h/mês | $7/mês = Always-On + scale |

**Para processar 100k msgs/dia:**
- Upstash: $10/mês
- R2: $1.50/mês (10 GB)
- Grafana: Continua free
- Render: $7/mês
**Total: ~$19/mês** para 10x mais capacidade

---

## **Migração para AWS (futuro)**

Pipeline já está "AWS-ready":
```python
# Mudanças necessárias:
KAFKA → AWS MSK (API Kafka compatível)
MINIO → AWS S3 (API S3 compatível)
GRAFANA → Amazon Managed Grafana

# Código: < 10 linhas (só credenciais!)
# Tempo: ~4 horas de migração
# Custo AWS: ~$300/mês (produção real)
```

---

## **Suporte**

📧 Dúvidas? Consulte:
1. **DEPLOY_CLOUD.md** (troubleshooting detalhado)
2. **render.yaml** (comentários inline)
3. **.env.cloud.template** (explicação de cada variável)

🐛 Erros comuns:
- **Kafka auth failed:** Verificar SASL_USERNAME ≠ SASL_PASSWORD
- **R2 access denied:** Endpoint sem `http://`, só hostname
- **Render não executa:** Schedule está em UTC (ajustar timezone)
- **10k msgs excedido:** Aumentar intervalo ou reduzir tickers

---

## ✅ **Próximos Passos**

1. ⏱️ **Agora (10 min):** Ler DEPLOY_CLOUD.md Fase 1
2. ⏱️ **+30 min:** Cadastrar serviços (Upstash, R2, Grafana, Render)
3. ⏱️ **+20 min:** Testar local com .env.cloud
4. ⏱️ **+30 min:** Deploy no Render
5. ⏱️ **+10 min:** Validar tudo funcionando

**Total: 1h30min → Pipeline em produção cloud!** 🚀

---

**Bom deploy!** 🌩️
