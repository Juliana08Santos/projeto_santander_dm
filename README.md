# Projeto Santander - Engenharia de Dados

Pipeline de análise de investimentos e indicadores econômicos do mercado brasileiro.

## Sobre o Projeto

Pipeline completo de dados desenvolvido para o Case Técnico da Academia Santander. A solução cobre:
- Extração e ingestão de dados de múltiplas fontes
- Armazenamento em camadas (Bronze, Silver, Gold)
- Observabilidade e monitoramento
- Segurança e conformidade com LGPD
- Arquitetura reproduzível

## Dados Utilizados

- Ações da B3: PETR4, VALE3, ITUB4, BBDC4, ABEV3, WEGE3, RENT3, BBAS3, MGLU3, LREN3
- Indicadores Econômicos: SELIC, IPCA, Dólar PTAX, CDI
- Dados simulados de clientes e carteiras (ficcionais)

---

## Como Executar

### Jeito rápido

```bash
INICIAR_TUDO.bat
```

Instala tudo e executa o pipeline. Demora uns 10-15 minutos.

### Passo a passo

```bash
# Instalar
instalar.bat

# Executar
executar.bat

# Testar (opcional)
testar.bat
```

### Manualmente

```bash
pip install -r requirements.txt
python src/data_pipeline.py
```

Ou abra os notebooks no VS Code e execute célula por célula.
- `testar.bat` - Testes automatizados

Os dados processados ficam salvos em data/bronze, data/silver e data/gold.

---

## Arquitetura

### Camadas Medallion

**Bronze (Dados Brutos)**
- Extração direto das fontes: Yahoo Finance, API BCB, SQLite
- Formato original, sem transformações
- Armazenado em Parquet

**Silver (Dados Limpos)**
- Limpeza e padronização
- Remoção de duplicatas
- Mascaramento LGPD (SHA-256 para CPF)

**Gold (Dados Agregados)**
- KPIs e métricas calculadas
- Dados consolidados para análise
- Pronto para dashboards
```

### Componentes

**Ingestão**
- Batch: notebooks Jupyter
- Streaming: continuous_polling.py
- Change detection com hash MD5

**Armazenamento**
- Local: Parquet
- Databricks: Delta Lake (opcional)
- Particionado por data

**Observabilidade** 
- Logs estruturados
- Métricas: tempo, throughput, success rate
- Alertas: INFO, WARNING, CRITICAL

**Segurança LGPD**
- CPF: SHA-256 (irreversível)
- Email/telefone: redação parcial

## Estrutura do Projeto

```
projeto_santander_dm/
├── INICIAR_TUDO.bat                # Setup + execução completa
├── instalar.bat                    # Instala dependências
├── setup.ps1                       # Script PowerShell (alternativo)
├── executar.bat                    # Executa o pipeline
├── testar.bat                      # Testes automatizados
├── SCRIPTS.md                      # Documentação dos scripts
├── 01_bronze_extracao.ipynb        # Extração de dados brutos
├── 02_silver_limpeza.ipynb         # Limpeza e transformação
├── 03_gold_metricas.ipynb          # Agregação e métricas
├── 04_analise_visualizacao.ipynb   # Análises e gráficos
├── config.py                       # Configurações do projeto
├── requirements.txt                # Dependências
├── utils.py                        # Funções utilitárias
├── test_pipeline.py                # Testes do pipeline
├── src/
│   ├── data_pipeline.py           # Pipeline principal
│   ├── data_masking.py            # Mascaramento de dados sensíveis
│   ├── continuous_polling.py      # Polling em tempo real
│   └── observability.py           # Logs e monitoramento
├── data/
│   ├── bronze/                    # Dados brutos
│   ├── silver/                    # Dados transformados
│   └── gold/                      # Dados agregados
└── casedatamaster/                # Package principal
```

## Instalação Manual

Precisa de Python 3.8+ instalado.

```bash
python --version
pip install -r requirements.txt
```

Se o pip não funcionar: `python -m pip install -r requirements.txt`

## Configuração (Opcional)

O projeto funciona sem alterações. Para personalizar, edite config.py:

```python
YAHOO_PERIOD = "2y"  # Alterar período
TICKERS_B3 = ["PETR4.SA", "VALE3.SA"]  # Adicionar ações
```

## Executando os Notebooks

Execute na ordem:

1. 01_bronze_extracao.ipynb - Extração de dados brutos (2-3 min)
2. 02_silver_limpeza.ipynb - Limpeza e transformação (1-2 min)
3. 03_gold_metricas.ipynb - Cálculo de métricas (1-2 min)
4. 04_analise_visualizacao.ipynb - Análises e gráficos (2-3 min)

Ou execute tudo de uma vez:

```bash
python src/data_pipeline.py
```

Resultados salvos em data/bronze, data/silver, data/gold.

## Requisitos do Case

| Requisito | Onde está |
|-----------|------------|
| Extração de Dados | 01_bronze_extracao.ipynb |
| Ingestão (Batch + Streaming) | Notebooks + continuous_polling.py |
| Armazenamento | data_pipeline.py (Parquet/Delta Lake) |
| Observabilidade | observability.py |
| Segurança LGPD | data_masking.py |
| Mascaramento | data_masking.py (SHA-256, redação) |
| Arquitetura Escalavel | Bronze-Silver-Gold |
| Escalabilidade | Suporte PySpark |
| Reprodutibilidade | Scripts + requirements.txt |

## Funcionalidades

Extração automatizada, transformação, mascaramento LGPD, agregações, polling tempo real, observabilidade, testes automatizados, validação de qualidade, retry em falhas, change detection.

## Tecnologias

- Python 3.8+, Pandas, NumPy
- yfinance (cotações), requests (APIs)
- Matplotlib, Seaborn
- PySpark (opcional), Delta Lake (opcional)
- pytest, black, flake8

## Indicadores

- Retorno diário e acumulado
- Volatilidade (risco)
- Sharpe Ratio
- Correlações entre ativos
- Beta, Covariância
- Volume médio, Drawdown
- KPIs mensais/trimestrais

## Observações

- O polling contínuo simula variações. Para dados reais precisa de API key
- Funciona local (Parquet) ou no Databricks (Delta Lake)
- Todos os dados de clientes são ficcionais
- Pipeline completo demora 5-10 minutos
- Ocupa cerca de 50-100 MB

---

Projeto desenvolvido para o Case Técnico Santander - Academia Data Master
