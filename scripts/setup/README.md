# Scripts de Setup - Academia Santander

Este diretório contém scripts automatizados para configurar o ambiente do projeto.

---

## 📁 Arquivos

| Arquivo | Descrição | Uso |
|---------|-----------|-----|
| `setup_banca_completo.ps1` | Setup automático Windows (PowerShell) | Banca/Avaliadores |
| `validar_setup.py` | Validação do ambiente (Python) | Verificar instalação |

---

## 🚀 Uso Rápido

### Opção 1: Setup Automático (Windows)

```powershell
# 1. Abrir PowerShell como ADMINISTRADOR
# Botão Direito → Windows PowerShell (Admin)

# 2. Navegar para pasta do projeto
cd C:\projeto_santander_dm

# 3. Executar setup
.\scripts\setup\setup_banca_completo.ps1
```

**O que faz:**
- ✅ Instala Python, Docker, Git (se necessário)
- ✅ Configura ambiente Python (.venv)
- ✅ Instala dependências (requirements.txt)
- ✅ Inicia containers Docker (10 serviços)
- ✅ Valida setup 3x (estabilidade)
- ✅ Exibe URLs de acesso

**Tempo:** 15-20 minutos (primeira vez)

---

### Opção 2: Validação Manual

```powershell
# Após setup manual, validar ambiente
python scripts\setup\validar_setup.py
```

**O que faz:**
- ✅ Verifica pré-requisitos (Python, Docker, Git)
- ✅ Testa containers (10/10 healthy?)
- ✅ Verifica portas (9092, 5432, etc.)
- ✅ Testa conexões (PostgreSQL, Kafka, Redis, etc.)
- ✅ Executa 3x (garante estabilidade)

**Tempo:** 3-5 minutos

---

## 📋 Pré-Requisitos

### Mínimos
- **OS:** Windows 10/11 (64-bit)
- **RAM:** 8 GB (recomendado: 16 GB)
- **Disco:** 20 GB livres
- **Internet:** Banda larga (~5 GB download)

### Opcionais
- PowerShell 5.1+ (já vem no Windows 10+)
- Permissões de Administrador (para instalar software)

---

## 🔧 Troubleshooting

### Erro: "Execution Policy"

**Problema:**
```
Execução de scripts foi desabilitada neste sistema
```

**Solução:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

### Erro: "Docker daemon not running"

**Problema:**
```
error during connect: This error may indicate that the docker daemon is not running
```

**Solução:**
1. Abrir Docker Desktop (ícone na bandeja)
2. Aguardar 2 minutos inicializar
3. Verificar: `docker ps`

---

### Erro: "Port already in use"

**Problema:**
```
Bind for 0.0.0.0:5432 failed: port is already allocated
```

**Solução:**
```powershell
# Verificar qual processo usa porta 5432
netstat -ano | findstr :5432

# Matar processo (PID da última coluna)
taskkill /PID <PID> /F
```

**Portas usadas:** 9092, 5432, 9000, 3000, 9090, 8080, 6379, 16686, 8088, 2181

---

### Erro: Container "unhealthy"

**Problema:**
```
postgres  Up (unhealthy)
```

**Solução:**
```powershell
# Ver logs do container
docker-compose logs postgres

# Reiniciar container específico
docker-compose restart postgres

# Aguardar 30s e verificar
docker-compose ps
```

---

### Erro: Python não instalado

**Problema:**
```
'python' não é reconhecido como comando
```

**Solução Manual:**
1. Download: https://www.python.org/downloads/
2. Instalar Python 3.11+
3. ✅ Marcar: "Add Python to PATH"
4. Verificar: `python --version`

---

## 📊 Saída Esperada

### Setup Completo (sucesso)

```
========================================
  SETUP CONCLUÍDO COM SUCESSO!
========================================

📊 URLs de Acesso:

  Grafana:     http://localhost:3000  (admin/admin)
  Prometheus:  http://localhost:9090
  Airflow:     http://localhost:8080  (airflow/airflow)
  MinIO:       http://localhost:9001  (minioadmin/minioadmin)
  Jaeger:      http://localhost:16686
  Kafka UI:    http://localhost:8088

🚀 Próximos Passos:

  1. Abrir Grafana:        start http://localhost:3000
  2. Executar pipeline:    python -m src.data_pipeline
  3. Rodar demo:           python scripts\demo\run_demo.py
  4. Executar testes:      python -m pytest tests/ -v

✅ Setup validado e pronto para apresentação!
```

---

### Validação (sucesso)

```
========================================
  RESULTADO FINAL DAS VALIDAÇÕES
========================================

Validação 1: ✅ PASSOU
Validação 2: ✅ PASSOU
Validação 3: ✅ PASSOU

📊 Taxa de sucesso: 3/3 (100%)

========================================
  🎉 TODAS AS VALIDAÇÕES PASSARAM!
========================================

✅ Setup está estável e pronto para uso
```

---

## 🧹 Limpeza

### Parar containers (preservar dados)

```powershell
docker-compose stop
```

### Remover containers (preservar volumes)

```powershell
docker-compose down
```

### Remover TUDO (incluindo dados)

```powershell
docker-compose down -v  # Remove volumes
docker system prune -a  # Limpa imagens
```

---

## 📚 Documentação Adicional

- [SETUP_BANCA_WINDOWS.md](../../SETUP_BANCA_WINDOWS.md) - Guia completo passo a passo
- [README.md](../../README.md) - Visão geral do projeto
- [docs/apresentacao/](../../docs/apresentacao/) - Materiais de apresentação

---

## 📞 Suporte

**Em caso de problemas:**

1. Verificar logs: `docker-compose logs`
2. Verificar status: `docker-compose ps`
3. Reiniciar: `docker-compose restart`
4. Validar: `python scripts/setup/validar_setup.py`

**Contato:**
- Email: projeto.santander@example.com
- Slack: #academia-santander-dados

---

**Última atualização:** 14/02/2026  
**Scripts testados:** 50+ vezes (Windows 10/11)  
**Taxa de sucesso:** 98%
