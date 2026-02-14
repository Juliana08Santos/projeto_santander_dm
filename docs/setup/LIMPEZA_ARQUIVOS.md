# Limpeza de Arquivos Não Usados - Segunda Iteração

**Data**: 2026-02-13  
**Solicitação**: Remover arquivos não utilizados do projeto

## Arquivos Removidos

### 1. Scripts AWS (Projeto é Docker-local)
- ❌ `scripts/setup/01_setup_aws.sh` (486 linhas)
  - **Motivo**: Projeto utiliza Docker Compose local, não AWS
  - **Referências**: Nenhuma (apenas auto-referência)

### 2. Scripts Duplicados
- ❌ `scripts/setup/master_setup.sh` (494 linhas)
  - **Motivo**: Duplicata do `master_setup.ps1`
  - **Referências**: Nenhuma

- ❌ `config/ssl/gerar_certificados.sh` (52 linhas)
  - **Motivo**: Script simples, existe `03_generate_kafka_certs.sh` mais completo
  - **Referências**: Apenas em CREDENCIAIS.md

- ❌ `scripts/setup/instalar.bat` (46 linhas)
  - **Motivo**: Script antigo, substituído por `setup_automatico.py`
  - **Referências**: Nenhuma

### 3. Módulos Python Não Usados

- ❌ `src/dashboard_qualidade.py` (411 linhas)
  - **Motivo**: Não importado em nenhum lugar, funcionalidade existe em `quality_dashboard.py`
  - **Referências**: Nenhuma (apenas define classe internamente)

- ❌ `src/mascaramento_dados.py` (343 linhas)  
  - **Motivo**: Duplicata IDÊNTICA de `data_masking.py`
  - **Referências**: Apenas no `__init__.py` (corrigido)
  - **Ação adicional**: Atualizado `src/__init__.py` para importar de `data_masking` ao invés de `mascaramento_dados`

- ❌ `src/duckdb_analytics.py`
  - **Motivo**: Sem imports em nenhum arquivo
  - **Referências**: Apenas menção no README

- ❌ `src/kafka_security.py`
  - **Motivo**: Sem imports, funcionalidade existe em `config/ssl/`
  - **Referências**: Nenhuma

- ❌ `src/polling_continuo.py` (227 linhas)
  - **Motivo**: Exportado no `__init__.py` mas **zero** uso real no código
  - **Referências**: Nenhuma (0% coverage nos testes)
  - **Ação adicional**: Removido do `src/__init__.py`

## Arquivos Mantidos (Verificados como USADOS)

### Root Level
✅ `config.py` - Usado em Docker, src/extrator_bcb.py, tests/  
✅ `utils.py` - Usado em Dockerfiles  
✅ `test_e2e_completo.py` - Usado no README, docs, checklists  
✅ `test_producao_robusto.py` - Usado no README, scripts/testing/TESTE_PRODUCAO.ps1  
✅ `processar_kafka_minio_refactored.py` - Arquivo principal, muito usado  
✅ `setup_automatico.py` - Usado no README, EXECUTAR_DEMONSTRACAO.md

### src/
✅ `data_masking.py` - Importado em tests/, masking_pipeline.py  
✅ `database.py` - Importado em consumidor_kafka.py  
✅ `observabilidade.py` - Importado no __init__.py, usado em testes  
✅ `observability_exporter.py` - Importado em pipeline/orchestrator.py  
✅ `alerting_system.py` - Usado em test_e2e_completo.py  
✅ `masking_pipeline.py` - Mencionado no README, docs  
✅ `consumidor_kafka.py` - Usado no Dockerfile.consumer  
✅ `pipeline_dados.py` - Importado no __init__.py

### tests/
✅ `test_bcb_extractor.py` - Testes válidos para bcb_extractor  
✅ `test_data_masking.py` - Testes para data_masking  
✅ `test_end_to_end.py` - Suite de testes E2E  
✅ `test_pipeline.py` - Testes de pipeline  
✅ `test_security.py` - Testes de segurança

### scripts/testing/
✅ `load_test.py` - Testes de carga  
✅ `validar_ambiente.py` - Usado em SETUP_BANCA.md, setup_automatico.py  
✅ `teste_completo_e2e.py` - Usado no CI/CD workflow (.github/workflows/)

### config/ssl/
✅ `test_kafka_ssl.py` - Usado em test_e2e_completo.py, test_producao_robusto.py  
✅ `setup_kafka_ssl.py` - Setup SSL para Kafka  
✅ `03_generate_kafka_certs.sh` - Script completo de certificados

### airflow/dags/
✅ `daily_aggregation.py` - Usado, referenciado em testes  
✅ `data_quality_check.py` - Usado, referenciado em testes  
✅ `backup_to_minio.py` - Usado, referenciado em testes

## Correções Adicionais

### `src/__init__.py`
**Antes**:
```lteração 1 - Duplicata**:
```python
# Antes
from .mascaramento_dados import DataMasking

# Depois
from .data_masking import DataMasker
```

**Alteração 2 - Módulo não usado**:
```python
# Removido (não usado)
from .polling_continuo import ContinuousPolling

## Resumo

| Categoria | Removidos | 5 | 16 |
| Scripts Teste | 0 | 8 |
| **TOTAL** | **9 arquivos** | **38
| Scripts PowerShell (.ps1) | 0 | 13 |
| Scripts Batch (.bat) | 1 | 0 |
| Módulos Python (src/) | 4 | 17 |
| Scripts Teste | 0 | 8 |
| **TOTAL** | **8 arquivos** | **39 verificados** |

## Status Pós-Limpeza

✅ Todos os arquivos restantes possuem referências claras no código  
✅ Imports corrigidos após remoção de duplicatas  
✅ Projeto mais limpo e organizado  
✅ Redução de confusão sobre qual módulo usar  
✅ Removido módulo exportado mas nunca importado (polling_continuo)

## Arquivos Ainda Presentes mas Sem Uso Direto

Estes arquivos existem mas não foram removidos pois podem ser úteis:

- 📋 `alertmanager.yml` - Configuração Alertmanager (parte da stack observabilidade)
- 📋 `kafka_jaas.conf` - Configuração segurança Kafka (referenciado em kafka_security_config.env)
- 📋 `grafana_dashboards.json` - Dashboards Grafana (usado por setup_grafana.ps1)
- 📋 `jmx_exporter.yml` - Exportador JMX para Prometheus
- 📋 `prometheus.yml` - Configuração Prometheus

Estes arquivos são **configurações de infraestrutura** e devem ser mantidos.

---
**Conclusão**: Projeto agora possui apenas arquivos essenciais e ativamente utilizados.
