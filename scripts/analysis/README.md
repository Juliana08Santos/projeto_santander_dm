# Scripts de Análise

Esta pasta contém scripts de análise arquitetural, comparações e propostas.

## Arquivos

### analyze_duplication.py
Analisa duplicação de dados entre batch e streaming:
- Calcula overlap entre last price e close price
- Explica Lambda Architecture
- Justifica ~3% de duplicação aceitável

### compare_batch_vs_streaming.py
Compara diferenças entre pipelines:
- Frequência (diária vs 5 minutos)
- Volume de dados
- Estrutura de arquivos
- Casos de uso

### compare_streaming_before_after.py
Compara arquitetura antiga vs nova:
- **Antes**: CSV files + PostgreSQL
- **Depois**: Parquet + MinIO unificado
- Benefícios da mudança

### proposal_unification.py
Proposta de unificação da arquitetura:
- Unificar batch/ e streaming/ nos mesmos buckets
- Lambda Architecture explicada
- Benefícios da consolidação

### MAPA_FLUXO_DADOS.py
Diagrama visual completo do fluxo de dados:
- 🔵 **Batch**: Yahoo → Airflow → Bronze/batch/ → Silver/batch/ → Gold/
- 🟣 **Streaming**: Yahoo → Kafka → Consumer → Bronze/streaming/ → Silver/streaming/
- Explicação de cada etapa

## Propósito

Estes scripts documentam decisões arquiteturais:
- ✅ **Por que Lambda Architecture?**
- ✅ **Por que unificar batch e streaming?**
- ✅ **Por que Parquet em vez de CSV?**
- ✅ **Como justificar duplicação de dados?**

## Como Usar

### Ver Diagrama de Fluxo
```bash
python MAPA_FLUXO_DADOS.py
```

### Analisar Duplicação
```bash
python analyze_duplication.py
```

### Comparar Arquiteturas
```bash
python compare_batch_vs_streaming.py
```

## Para a Banca

Use estes scripts para responder:

**P: "Por que você tem dados duplicados?"**
→ `python analyze_duplication.py`

**P: "Qual a diferença entre batch e streaming?"**
→ `python compare_batch_vs_streaming.py`

**P: "Para onde vão os dados?"**
→ `python MAPA_FLUXO_DADOS.py`

## Navegação

- [Voltar para raiz](../../README.md)
- [Scripts de monitoramento](../monitoring/README.md)
- [Scripts de teste](../testing/README.md)
