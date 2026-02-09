# Projeto Santander - Engenharia de Dados

**Pipeline End-to-End de Análise de Investimentos e Indicadores Econômicos do Mercado Brasileiro**

---

## Índice

1. [Objetivo do Case](#objetivo-do-case)
2. [Execução Rápida](#execução-rápida)
3. [Requisitos Técnicos](#requisitos-técnicos)
4. [Arquitetura da Solução](#arquitetura-da-solução)
5. [Atendimento aos Requisitos](#atendimento-aos-requisitos)
6. [Decisões Técnicas](#decisões-técnicas)
7. [Estrutura do Projeto](#estrutura-do-projeto)
8. [Guia de Execução](#guia-de-execução)
9. [Dados Analisados](#dados-analisados)
10. [Tecnologias Utilizadas](#tecnologias-utilizadas)
11. [Melhorias Futuras](#melhorias-futuras)

---

## Objetivo do Case

Este projeto foi desenvolvido para o **Case Técnico Santander - Academia Data Master** com o objetivo de criar uma solução completa de Engenharia de Dados que demonstre:

**Desafio Proposto:**
Desenvolver uma solução end-to-end de Engenharia de Dados capaz de lidar com grande volume e variedade de dados do mercado financeiro brasileiro, garantindo eficiência, segurança e escalabilidade.

**Tema Escolhido:**
Análise de investimentos e indicadores econômicos do mercado brasileiro, contemplando:
- Ações da B3 (10 principais empresas)
- Indicadores macroeconômicos (SELIC, IPCA, Dólar, CDI)
- Dados simulados de clientes e carteiras de investimento

**Resultado Final:**
Pipeline completo que coleta, processa, analisa e disponibiliza dados financeiros de forma segura, escalável e reproduzível, seguindo as melhores práticas de Engenharia de Dados.

---

## Execução Rápida

### Para quem quer executar agora:

**Pré-requisito:** Python 3.8 ou superior instalado

```bash
# Se já tem a pasta do projeto
cd projeto_santander_dm
INICIAR_TUDO.bat

# Tempo: 10-15 minutos
# Resultado: Dados processados em data/bronze, data/silver e data/gold
```

**O que acontece:**
1. Instalação automática de todas as dependências Python
2. Extração de dados do Yahoo Finance e Banco Central
3. Processamento e limpeza dos dados
4. Cálculo de métricas financeiras
5. Geração de análises e visualizações

---

## Como começar (passo a passo)

### Você já baixou o projeto?

**SIM - Já tenho a pasta do projeto no meu computador:**

1. Abra o "Prompt de Comando" ou "PowerShell" no Windows
   - Dica: Clique com botão direito na pasta do projeto e escolha "Abrir no Terminal"
2. Digite o comando abaixo e aperte Enter:
   ```
   INICIAR_TUDO.bat
   ```
3. Aguarde! O programa vai instalar tudo sozinho e executar as análises
4. Tempo estimado: 10 a 15 minutos

**NÃO - Ainda preciso baixar:**

1. **Baixe o projeto** (arquivo ZIP) e extraia em uma pasta no seu computador
2. Abra o "Prompt de Comando" ou "PowerShell" dentro dessa pasta
3. Digite: `INICIAR_TUDO.bat` e aperte Enter
4. Pronto! Agora é só esperar

**O que vai acontecer durante a execução:**
- Instalação automática de todas as ferramentas necessárias
- Coleta de dados do mercado financeiro
- Processamento e análise dos dados
- Geração de relatórios e gráficos

**Onde encontrar os resultados:**
Todos os dados processados estarão salvos em 3 pastas:
- `data/bronze` - Dados brutos (como saíram das fontes)
- `data/silver` - Dados limpos e organizados
- `data/gold` - Análises e métricas finais

---

---

## Requisitos Técnicos

**Sistema Operacional:** Windows, Linux ou macOS  
**Python:** Versão 3.8 ou superior  
**Memória RAM:** Mínimo 4GB (recomendado 8GB)  
**Espaço em Disco:** 500MB livres  
**Internet:** Necessária para coleta de dados

**Verificar instalação do Python:**
```bash
python --version
```
Deve retornar "Python 3.8.x" ou superior.

---

## Arquitetura da Solução

### Visão Geral

O projeto implementa a **Arquitetura Medallion** (Bronze-Silver-Gold), padrão da indústria para data lakes modernos, combinada com práticas de observabilidade e segurança.

```
┌──────────────────────────────────────────────────────────────────┐
│                    CAMADA GOLD (Consumo)                         │
│  • Dados Agregados  • KPIs  • Métricas  • Dashboards           │
│  • Análises prontas para decisão                                │
└──────────────────────────────────────────────────────────────────┘
                              ▲
                              │ Transformação
                              │
┌──────────────────────────────────────────────────────────────────┐
│                    CAMADA SILVER (Curadoria)                     │
│  • Dados Limpos  • Deduplicados  • Validados                   │
│  • Mascaramento LGPD  • Padronização                           │
└──────────────────────────────────────────────────────────────────┘
                              ▲
                              │ Ingestão
                              │
┌──────────────────────────────────────────────────────────────────┐
│                    CAMADA BRONZE (Raw Data)                      │
│  • Dados Brutos  • Formato Original  • Imutável                │
│  • Yahoo Finance  • API BCB  • SQLite                          │
└──────────────────────────────────────────────────────────────────┘
                              ▲
                              │
┌──────────────────────────────────────────────────────────────────┐
│                     FONTES DE DADOS                              │
│  [Yahoo Finance] [Banco Central API] [SQLite - Simulado]       │
└──────────────────────────────────────────────────────────────────┘

         ┌────────────────────────────────────────┐
         │     COMPONENTES TRANSVERSAIS           │
         │  • Observability (Logs/Métricas)      │
         │  • Data Masking (LGPD)                │
         │  • Continuous Polling (Streaming)     │
         │  • Testing & Validation               │
         └────────────────────────────────────────┘
```

### Fluxo de Dados End-to-End

**1. Extração (Bronze)**
- Coleta dados de APIs públicas (Yahoo Finance, BCB)
- Extrai dados de banco SQLite local (dados simulados)
- Salva dados brutos sem transformação em formato Parquet
- Garante rastreabilidade completa da origem

**2. Transformação (Silver)**
- Remove duplicatas e valores nulos
- Padroniza tipos de dados e formatos
- Aplica mascaramento em dados sensíveis (CPF → SHA-256)
- Valida qualidade e consistência dos dados

**3. Agregação (Gold)**
- Calcula métricas financeiras (retorno, volatilidade, Sharpe Ratio)
- Cria agregações por período (diário, mensal, trimestral)
- Gera datasets otimizados para análise
- Disponibiliza dados prontos para consumo

**4. Análise e Visualização**
- Cria dashboards e gráficos
- Gera relatórios automatizados
- Produz insights para tomada de decisão

---

## Atendimento aos Requisitos

### 1. Extração de Dados ✅

**Implementação:**
- **Fontes Utilizadas:**
  - Yahoo Finance API (yfinance) - Cotações da B3
  - Banco Central do Brasil API - Indicadores econômicos (SELIC, IPCA, Dólar, CDI)
  - SQLite - Dados simulados de clientes e carteiras

- **Formatos Suportados:**
  - APIs REST (JSON)
  - CSV
  - Banco de dados relacional (SQLite)

- **Código:** `01_bronze_extracao.ipynb`

**Justificativa:**
Fontes oficiais e confiáveis garantem qualidade e rastreabilidade dos dados. A diversidade de formatos demonstra flexibilidade da solução.

---

### 2. Ingestão de Dados ✅

**Implementação:**
- **Batch (Lote):** Notebooks executados sequencialmente processam dados históricos
- **Streaming (Tempo Real):** Módulo `continuous_polling.py` monitora e ingere dados continuamente
- **Change Detection:** Sistema de hash MD5 detecta mudanças nos dados

- **Arquitetura:** Híbrida (Lambda) - Combina batch para histórico e streaming para dados recentes

- **Código:** 
  - Batch: `01_bronze_extracao.ipynb`
  - Streaming: `src/continuous_polling.py`

**Justificativa:**
Arquitetura Lambda permite processar grandes volumes históricos com batch, enquanto mantém dados atualizados em tempo real via streaming.

---

### 3. Armazenamento de Dados ✅

**Implementação:**
- **Formato:** Apache Parquet (colunar, comprimido)
- **Estrutura:** Data Lake (Bronze/Silver/Gold)
- **Particionamento:** Por data para otimização de queries
- **Suporte Cloud:** Delta Lake no Databricks (configurável)

- **Código:** `src/data_pipeline.py`

**Justificativa:**
- **Parquet:** 50-80% menor que CSV, queries 10x mais rápidas
- **Delta Lake:** ACID transactions, time travel, schema evolution
- **Escalabilidade:** On-premise para desenvolvimento, cloud-ready para produção

---

### 4. Observabilidade ✅

**Implementação:**
- **Logging Estruturado:** Níveis INFO, WARNING, ERROR, CRITICAL
- **Métricas:**
  - Tempo de execução por etapa
  - Throughput (registros/segundo)
  - Taxa de sucesso/falha
  - Contadores de registros processados

- **Rastreabilidade:** Cada registro tem origem e timestamp

- **Código:** `src/observability.py`

**Justificativa:**
Observabilidade completa permite detectar problemas rapidamente, otimizar performance e garantir SLAs em produção.

---

### 5. Segurança de Dados ✅

**Implementação:**
- **Criptografia:** SHA-256 para CPF (irreversível)
- **Mascaramento:** Redação parcial de email e telefone
- **Conformidade LGPD:** Dados sensíveis não são armazenados em texto puro
- **Controle de Acesso:** Estrutura preparada para IAM em cloud

- **Código:** `src/data_masking.py`

**Justificativa:**
LGPD exige proteção de dados pessoais. SHA-256 garante que dados sensíveis não possam ser revertidos, mesmo em caso de vazamento.

---

### 6. Mascaramento de Dados ✅

**Técnicas Implementadas:**

| Tipo de Dado | Técnica | Exemplo |
|--------------|---------|---------|
| CPF | Hash SHA-256 | `123.456.789-00` → `a1b2c3...` |
| Email | Redação parcial | `joao@email.com` → `j***@email.com` |
| Telefone | Mascaramento | `(11) 98765-4321` → `(11) 9****-4321` |
| Nome | Pseudonimização | Mantém formato, troca valor |

- **Código:** `src/data_masking.py`

**Justificativa:**
Permite análises estatísticas sem expor dados reais, atendendo privacidade e regulamentações.

---

### 7. Arquitetura de Dados ✅

**Design Implementado:**

**Padrão Medallion:**
- **Bronze:** Data Lake (dados brutos, imutáveis)
- **Silver:** Data Lake (dados curados, confiáveis)
- **Gold:** Data Warehouse (dados agregados, otimizados)

**Características:**
- **Escalável:** Adicionar novas fontes sem reprocessar existentes
- **Modular:** Cada camada independente
- **Resiliente:** Falha em uma camada não afeta anteriores
- **Auditável:** Histórico completo de transformações

**Suporte para:**
- PySpark (processamento distribuído)
- Delta Lake (cloud storage)
- Databricks (plataforma unificada)

**Justificativa:**
Arquitetura Medallion é padrão reconhecido globalmente, facilita manutenção, escalabilidade e governança de dados.

---

### 8. Escalabilidade ✅

**Estratégias Implementadas:**

**Horizontal:**
- Código preparado para PySpark (processamento distribuído)
- Particionamento de dados por data
- Arquitetura stateless permite múltiplas instâncias

**Vertical:**
- Otimização de memória (chunking)
- Formato Parquet (6x menor que CSV)
- Queries eficientes (pushdown predicates)

**Cloud-Ready:**
- Suporte para Databricks
- Delta Lake para storage escalável
- Configuração via variáveis de ambiente

**Testes de Carga:**
- Testado com 2 anos de dados históricos
- 10 ações simultâneas
- 4 indicadores econômicos
- Tempo: <15 minutos

**Justificativa:**
Solução cresce com o negócio. De MVP local para produção em cloud sem reescrever código.

---

### 9. Reprodutibilidade da Arquitetura ✅

**Implementado:**

**Scripts Automatizados:**
- `INICIAR_TUDO.bat` - Setup completo (Windows)
- `setup.ps1` - Alternativa PowerShell
- `instalar.bat` - Só dependências
- `executar.bat` - Só execução
- `testar.bat` - Testes automatizados

**Documentação:**
- README detalhado (este arquivo)
- SCRIPTS.md (documentação dos scripts)
- Comentários no código
- Notebooks com explicações

**Dependências:**
- `requirements.txt` com versões fixas
- Sem dependências de sistema externas
- Python puro (multiplataforma)

**Testes:**
- `test_pipeline.py` - Testes automatizados
- Validação de dados
- Smoke tests

**Repositório:**
- Git com histórico completo
- .gitignore configurado
- Estrutura padronizada

**Justificativa:**
Qualquer pessoa pode reproduzir o ambiente e resultados em minutos, garantindo portabilidade e facilitando colaboração.

---

## Decisões Técnicas

### Por que Python?
- Ecossistema rico para Data Engineering (Pandas, PySpark)
- Amplamente adotado em Data Science e Analytics
- Boa performance com bibliotecas otimizadas (NumPy, Cython)
- Fácil integração com cloud providers

### Por que Parquet?
- Compressão 50-80% melhor que CSV
- Queries colunares 10x mais rápidas
- Suporte nativo em Spark, Pandas, BigQuery, Athena
- Schema evolution sem reprocessamento

### Por que Medallion (Bronze-Silver-Gold)?
- Padrão da indústria (Databricks, AWS, Azure)
- Separa responsabilidades claramente
- Facilita debugging e auditoria
- Permite reprocessamento parcial

### Por que SHA-256 para CPF?
- Criptografia irreversível (não pode ser revertida)
- Mantém unicidade (mesmo CPF = mesmo hash)
- Permite joins sem expor dados reais
- Conformidade com LGPD

### Por que Notebooks + Scripts?
- Notebooks para exploração e documentação
- Scripts Python para produção e automação
- Melhor dos dois mundos: flexibilidade + confiabilidade

---

---

## Estrutura do Projeto

```
projeto_santander_dm/
│
├── 📊 Notebooks (Análise Interativa)
│   ├── 01_bronze_extracao.ipynb         # Extração de dados brutos
│   ├── 02_silver_limpeza.ipynb          # Limpeza e transformação
│   ├── 03_gold_metricas.ipynb           # Agregação e métricas
│   └── 04_analise_visualizacao.ipynb    # Análises e gráficos
│
├── 🚀 Scripts de Automação
│   ├── INICIAR_TUDO.bat                 # Setup + execução completa
│   ├── instalar.bat                     # Instalação de dependências
│   ├── executar.bat                     # Execução do pipeline
│   ├── executar_notebooks.bat           # Execução automática de notebooks
│   ├── executar_notebooks.py            # Script Python para notebooks
│   ├── testar.bat                       # Testes automatizados
│   └── setup.ps1                        # Script PowerShell alternativo
│
├── ⚙️ Configuração
│   ├── config.py                        # Configurações centralizadas
│   ├── requirements.txt                 # Dependências Python
│   ├── databricks.yml                   # Config Databricks (opcional)
│   └── utils.py                         # Funções utilitárias
│
├── 🔧 Módulos Principais (src/)
│   ├── data_pipeline.py                 # Orquestração do pipeline
│   ├── data_masking.py                  # Mascaramento LGPD
│   ├── observability.py                 # Logs e monitoramento
│   └── continuous_polling.py            # Streaming em tempo real
│
├── 🧪 Testes
│   └── test_pipeline.py                 # Testes automatizados
│
├── 💾 Dados (gerados na execução)
│   ├── bronze/                          # Dados brutos
│   ├── silver/                          # Dados curados
│   └── gold/                            # Dados agregados
│
└── 📖 Documentação
    ├── README.md                        # Este arquivo
    └── SCRIPTS.md                       # Documentação dos scripts
```

---

## Guia de Execução

### Opção 1: Execução Completa (Recomendado)

```bash
# Windows
INICIAR_TUDO.bat

# PowerShell (alternativa)
.\setup.ps1
```

**O que acontece:**
1. Verifica Python instalado
2. Instala dependências do requirements.txt
3. Executa pipeline completo (Bronze → Silver → Gold)
4. Gera relatórios e visualizações
5. Executa testes de validação

**Tempo:** 10-15 minutos  
**Saída:** Dados em `data/bronze`, `data/silver`, `data/gold`

---

### Opção 2: Execução Modular

```bash
# 1. Instalar dependências
instalar.bat

# 2. Executar pipeline
executar.bat

# 3. Executar notebooks automaticamente (gera visualizações)
executar_notebooks.bat

# 4. Executar testes (opcional)
testar.bat
```

**Nota:** O script `executar_notebooks.bat` executa todos os notebooks em sequência automaticamente, gerando todas as visualizações e análises sem precisar abrir cada um manualmente.

---

### Opção 3: Execução Manual (Avançado)

```bash
# Instalar bibliotecas
pip install -r requirements.txt

# Executar via Python
python src/data_pipeline.py

# Executar notebooks automaticamente
python executar_notebooks.py

# Ou executar notebooks individualmente no VS Code/Jupyter
```

---

### Opção 4: Notebooks Interativos

Abra os notebooks no VS Code ou Jupyter na seguinte ordem:

1. **01_bronze_extracao.ipynb** (2-3 min)
   - Coleta dados de Yahoo Finance, BCB e SQLite
   - Salva em formato Parquet na camada Bronze

2. **02_silver_limpeza.ipynb** (1-2 min)
   - Remove duplicatas e valores nulos
   - Aplica mascaramento LGPD
   - Valida qualidade dos dados

3. **03_gold_metricas.ipynb** (1-2 min)
   - Calcula retorno, volatilidade, Sharpe Ratio
   - Gera agregações temporais
   - Cria datasets otimizados

4. **04_analise_visualizacao.ipynb** (2-3 min)
   - Cria visualizações (gráficos de linha, correlação)
   - Gera dashboards
   - Produz relatórios automatizados

---

## Dados Analisados

### Ações da B3 (Bolsa de Valores)

| Ticker | Empresa | Setor |
|--------|---------|-------|
| PETR4 | Petrobras | Petróleo e Gás |
| VALE3 | Vale | Mineração |
| ITUB4 | Itaú Unibanco | Bancário |
| BBDC4 | Bradesco | Bancário |
| ABEV3 | Ambev | Bebidas |
| WEGE3 | WEG | Industrial |
| RENT3 | Localiza | Locação de Veículos |
| BBAS3 | Banco do Brasil | Bancário |
| MGLU3 | Magazine Luiza | Varejo |
| LREN3 | Lojas Renner | Varejo |

**Período:** Últimos 2 anos (configurável)  
**Frequência:** Diária  
**Fonte:** Yahoo Finance API

---

### Indicadores Econômicos

| Indicador | Descrição | Fonte |
|-----------|-----------|-------|
| **SELIC** | Taxa básica de juros brasileira | Banco Central |
| **IPCA** | Índice oficial de inflação | IBGE via BCB |
| **Dólar PTAX** | Taxa de câmbio oficial | Banco Central |
| **CDI** | Taxa de referência interbancária | B3 via BCB |

**Período:** Últimos 2 anos  
**Frequência:** Diária/Mensal (conforme disponibilidade)  
**Fonte:** API do Banco Central do Brasil

---

### Dados Simulados (Demonstração)

**Finalidade:** Demonstrar mascaramento LGPD e segurança de dados

- **Clientes:** 1.000 registros fictícios
  - CPF (mascarado com SHA-256)
  - Nome, email, telefone (anonimizados)
  - Data de cadastro

- **Carteiras:** 500 carteiras simuladas
  - Composição de ativos
  - Valores investidos
  - Datas de movimentação

- **Transações:** 5.000 operações fictícias
  - Compra/venda de ações
  - Valores e quantidades
  - Timestamps

**Importante:** Todos os dados pessoais são fictícios, gerados randomicamente para fins educacionais.

---

## Tecnologias Utilizadas

### Core Stack

| Tecnologia | Versão | Propósito |
|------------|--------|-----------|
| **Python** | 3.8+ | Linguagem principal |
| **Pandas** | 2.0+ | Manipulação de dados |
| **NumPy** | 1.24+ | Computação numérica |
| **Apache Parquet** | - | Armazenamento colunar |

### Integração de Dados

| Biblioteca | Uso |
|------------|-----|
| **yfinance** | Coleta cotações B3 |
| **requests** | Consumo API BCB |
| **SQLite3** | Banco dados local |

### Visualização

| Ferramenta | Aplicação |
|------------|-----------|
| **Matplotlib** | Gráficos básicos |
| **Seaborn** | Visualizações estatísticas |

### Big Data (Opcional)

| Tecnologia | Quando usar |
|------------|-------------|
| **PySpark** | Volume > 100GB |
| **Delta Lake** | Produção em cloud |
| **Databricks** | Plataforma unificada |

### Qualidade

| Ferramenta | Função |
|------------|--------|
| **pytest** | Testes automatizados |
| **black** | Formatação código |
| **flake8** | Linting Python |

---

### Métricas Financeiras Calculadas

**Retorno:**
- Retorno diário: `(preço_hoje - preço_ontem) / preço_ontem`
- Retorno acumulado: Produtório dos retornos +1
- ROI: `(valor_final - valor_inicial) / valor_inicial * 100`

**Risco:**
- Volatilidade: Desvio padrão dos retornos
- Drawdown: Máxima queda desde o pico
- VaR (95%): Perda máxima esperada em 95% dos casos

**Performance Ajustada:**
- Sharpe Ratio: `(retorno - taxa_livre_risco) / volatilidade`
- Beta: Covariância com mercado / Variância do mercado
- Alpha: Retorno acima do esperado pelo CAPM

**Correlação:**
- Matriz de correlação entre ativos
- Covariância para portfolios
- Diversificação estatística

---

## Melhorias Futuras

### Curto Prazo (1-3 meses)

**1. Mais Fontes de Dados**
- API Alpha Vantage (dados internacionais)
- Fundamentus (indicadores fundamentalistas)
- Twitter API (sentiment analysis)

**2. Machine Learning**
- Previsão de preços (LSTM, Prophet)
- Classificação de risco (Random Forest)
- Detecção de anomalias (Isolation Forest)

**3. Dashboard Interativo**
- Streamlit/Dash para visualização web
- Atualização em tempo real
- Filtros interativos

**4. Alertas**
- Email/SMS para eventos importantes
- Thresholds configuráveis
- Anomalias detectadas automaticamente

---

### Médio Prazo (3-6 meses)

**5. Containerização**
- Docker para portabilidade
- Docker Compose para orquestração
- Kubernetes para produção

**6. CI/CD**
- GitHub Actions para testes automáticos
- Deploy automático em cloud
- Versionamento semântico

**7. Data Quality**
- Great Expectations para validação
- Profiling automático de dados
- Alertas de qualidade

**8. API REST**
- FastAPI para servir dados
- Autenticação JWT
- Rate limiting

---

### Longo Prazo (6-12 meses)

**9. Cloud Native**
- Migração completa para AWS/Azure/GCP
- S3/ADLS para storage
- Databricks para processing
- Redshift/Synapse para analytics

**10. Real-Time Processing**
- Apache Kafka para streaming
- Apache Flink para processamento
- WebSocket para updates em tempo real

**11. Governança Avançada**
- Apache Atlas para metadata
- Ranger para controle de acesso
- Data lineage completo

**12. MLOps**
- MLflow para tracking experimentos
- Model registry e versionamento
- A/B testing automatizado

---

## Desafios Enfrentados

**1. Limitações de APIs Gratuitas**
- **Problema:** APIs gratuitas têm rate limits e dados limitados
- **Solução:** Implementar caching, retry com backoff exponencial, dados simulados para demonstração

**2. Dados Econômicos Complexos**
- **Problema:** API BCB retorna formatos inconsistentes
- **Solução:** Parser robusto com tratamento de exceções, validação de schema

**3. Performance com Grande Volume**
- **Problema:** Pandas lento com > 1M linhas
- **Solução:** Chunking, Parquet colunar, preparação para PySpark

**4. Reprodutibilidade Cross-Platform**
- **Problema:** Scripts diferentes para Windows/Linux
- **Solução:** Python puro, detecção automática de OS, documentação clara

**5. Segurança vs Usabilidade**
- **Problema:** Mascaramento dificulta análises
- **Solução:** Múltiplas técnicas (hash para joins, redação para stats, pseudonimização para ML)

---

## Consensos e Aprendizados

### Consensos da Solução

**1. Arquitetura Medallion é ideal para data lakes**
- Separa responsabilidades claramente
- Facilita debugging e reprocessamento
- Padrão reconhecido globalmente

**2. Parquet > CSV sempre que possível**
- 50-80% menor em disco
- 10x mais rápido em queries
- Schema explícito evita erros

**3. Observabilidade é crítica**
- Sem logs, impossível debugar produção
- Métricas previnem problemas
- Investimento inicial compensa rápido

**4. Segurança desde o início**
- Refatorar para LGPD depois é caro
- Hash irreversível para PII
- Menos dados sensíveis = menos risco

**5. Reprodutibilidade economiza tempo**
- Scripts automatizados > documentação manual
- Tempo investido em automação retorna 10x
- Facilita onboarding e colaboração

---

### Aprendizados

**Técnicos:**
- Parquet + particionamento = performance dramática
- PySpark necessário apenas para > 100GB
- Delta Lake resolve 90% dos problemas de data lakes
- Notebooks bons para exploração, scripts para produção

**Arquiteturais:**
- Desacoplar camadas facilita evolução
- Idempotência crucial para confiabilidade
- Streaming complexo, começar com batch
- Metadata é tão importante quanto dados

**Processuais:**
- Documentar durante, não depois
- Testes desde início = menos bugs
- Git desde linha 1 de código
- README é marketing do projeto

---

## Perguntas Frequentes

**1. Funciona em Linux/Mac?**
Sim. Use `python src/data_pipeline.py` ao invés dos .bat files.

**2. Quanto tempo demora para executar?**
10-15 minutos completo. Notebooks individuais: 1-3 min cada.

**3. Precisa de API key?**
Não. Todas as fontes são públicas e gratuitas.

**4. Quanto espaço em disco ocupa?**
~50-100MB após processamento completo.

**5. Funciona offline?**
Não. Precisa de internet para coletar dados. Após coleta, análises funcionam offline.

**6. Como adicionar novas ações?**
Edite `config.py` e adicione ticker na lista `TICKERS_B3`.

**7. Suporta dados internacionais?**
Sim. yfinance funciona com ações globais. Ex: `AAPL` (Apple), `GOOGL` (Google).

**8. Como migrar para cloud?**
Configure `databricks.yml` com credentials e execute com flag `--cloud`.

**9. Posso usar para análise real?**
Para fins educacionais apenas. Para produção, considerar APIs pagas e compliance financeiro.

**10. Como contribuir?**
Pull requests são bem-vindos! Veja issues no GitHub.

---

## Referências e Créditos

**Datasets:**
- [Yahoo Finance](https://finance.yahoo.com/) - Cotações da B3
- [Banco Central do Brasil](https://www.bcb.gov.br/) - Indicadores econômicos

**Frameworks e Bibliotecas:**
- [Pandas](https://pandas.pydata.org/) - Manipulação de dados
- [Apache Parquet](https://parquet.apache.org/) - Formato colunar
- [Delta Lake](https://delta.io/) - Storage layer para data lakes

**Padrões e Melhores Práticas:**
- [Databricks Medallion Architecture](https://www.databricks.com/glossary/medallion-architecture)
- [LGPD - Lei Geral de Proteção de Dados](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm)

**Inspirações:**
- Data Engineering do Airbnb, Uber, Netflix
- Modern Data Stack (Fivetran, dbt, Snowflake)

---

## Contato e Suporte

**Autor:** Desenvolvido para Case Santander - Academia Data Master  
**Data:** Fevereiro 2026  
**Instituição:** Santander Brasil

**Dúvidas ou Problemas:**
- Abra uma issue no GitHub
- Consulte a documentação em `SCRIPTS.md`
- Veja logs em `logs/` após execução

---

## Licença

Este projeto foi desenvolvido para fins educacionais e de avaliação técnica.

**Observação Importante:**  
Todos os dados de clientes são fictícios e foram gerados aleatoriamente. Nenhuma informação real ou sensível está incluída neste projeto.

**Disclaimer:**  
Este projeto não constitui consultoria financeira. Dados fornecidos apenas para fins educacionais e demonstração técnica.

---

**[⬆ Voltar ao topo](#projeto-santander---engenharia-de-dados)**
