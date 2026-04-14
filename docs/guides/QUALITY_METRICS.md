# Quality Metrics - Guia para 99% de Acurácia

## Introdução

Este guia explica como medir, monitorar e alcançar **99%+ de acurácia** em pipelines de dados através de métricas rigorosas de qualidade.

---

## 🎯 Definição de Acurácia Global

A **acurácia global** do projeto é calculada como média ponderada de 5 componentes:

```python
Acurácia Global = (
    20% × Ingestão +
    25% × Processamento +
    25% × Qualidade de Dados +
    15% × Observabilidade +
    15% × Segurança
)
```

**Meta:** ≥ 99.0%

---

## 📊 Componente 1: Ingestão (20%)

Mede a confiabilidade da extração de dados de fontes externas.

### Métricas

#### 1.1 API Success Rate
```python
success_rate = successful_requests / total_requests
# Meta: 99.5%+
```

#### 1.2 Schema Validation Rate
```python
validation_rate = records_passing_validation / total_records
# Meta: 100%
```

#### 1.3 Data Freshness
```python
freshness = avg_latency_minutes
# Meta: <3 minutos
```

#### 1.4 Error Rate
```python
error_rate = failed_requests / total_requests
# Meta: <0.5%
```

### Como Medir

```python
# src/ingestion/monitoring/ingestion_metrics.py
from prometheus_client import Counter, Histogram

api_requests_total = Counter(
    'api_requests_total',
    'Total de requests para APIs externas',
    ['source', 'status']
)

api_latency_seconds = Histogram(
    'api_latency_seconds',
    'Latência de requests',
    ['source']
)

schema_validation_rate = Gauge(
    'schema_validation_rate',
    'Taxa de validação de schema',
    ['source']
)
```

### Exemplo de Uso

```python
from src.ingestion.extractors.api_extractor import YahooFinanceExtractor

extractor = YahooFinanceExtractor()

# Track metrics
with track_api_call(source="yahoo_finance"):
    data = extractor.extract_stock_data("PETR4.SA")
    
    # Validar schema
    validated = [d for d in data if validate_schema(d)]
    validation_rate = len(validated) / len(data)
    
    schema_validation_rate.labels(source="yahoo_finance").set(validation_rate)
```

### Score de Ingestão

```python
def calculate_ingestion_score() -> float:
    """Calcula score de ingestão (0-100%)"""
    return (
        0.40 * api_success_rate +
        0.30 * schema_validation_rate +
        0.20 * (1 - error_rate) +
        0.10 * min(1.0, 3.0 / avg_latency_minutes)
    )

# Meta: ≥ 99.5%
```

---

## 🔄 Componente 2: Processamento (25%)

Mede a qualidade do processamento ETL e transformações.

### Métricas

#### 2.1 Processing Success Rate
```python
success_rate = successful_batches / total_batches
# Meta: 99%+
```

#### 2.2 Data Transformation Accuracy
```python
accuracy = correctly_transformed_records / total_records
# Meta: 99%+
```

#### 2.3 Throughput
```python
throughput = records_processed / time_seconds
# Meta: >333 rec/s (100k em 5 min)
```

#### 2.4 Recovery Rate
```python
recovery_rate = recovered_failures / total_failures
# Meta: 95%+
```

### Como Medir

```python
# src/pipeline/monitoring/processing_metrics.py
from prometheus_client import Counter, Histogram, Gauge

processing_batches_total = Counter(
    'processing_batches_total',
    'Batches processados',
    ['layer', 'status']
)

processing_latency_seconds = Histogram(
    'processing_latency_seconds',
    'Latência de processamento',
    ['layer', 'operation']
)

processing_throughput = Gauge(
    'processing_throughput_records_per_sec',
    'Throughput de processamento',
    ['layer']
)
```

### Exemplo de Validação

```python
def validate_transformation(bronze_df: pd.DataFrame, silver_df: pd.DataFrame) -> float:
    """Valida transformação bronze → silver"""
    
    # Verificar se todos os registros foram processados
    assert len(bronze_df) == len(silver_df), "Perda de registros na transformação"
    
    # Validar transformações específicas
    validations = []
    
    # 1. Timestamps convertidos corretamente
    validations.append(silver_df['timestamp'].dtype == 'datetime64[ns]')
    
    # 2. Mascaramento aplicado
    validations.append(silver_df['masked_field'].str.contains('***').all())
    
    # 3. Valores calculados corretos
    expected_total = bronze_df['qty'] * bronze_df['price']
    actual_total = silver_df['total']
    validations.append(np.allclose(expected_total, actual_total))
    
    return sum(validations) / len(validations)

# Meta: 100%
```

### Score de Processamento

```python
def calculate_processing_score() -> float:
    """Calcula score de processamento (0-100%)"""
    return (
        0.35 * processing_success_rate +
        0.35 * transformation_accuracy +
        0.20 * min(1.0, throughput / 333) +
        0.10 * recovery_rate
    )

# Meta: ≥ 99%
```

---

## ✅ Componente 3: Qualidade de Dados (25%)

Mede as 6 dimensões de qualidade de dados.

### As 6 Dimensões

#### 3.1 Accuracy (Precisão)
**Definição:** Dados refletem a realidade
**Métrica:** Schema validation rate
**Meta:** 99.5%+

```python
def measure_accuracy(data: pd.DataFrame, schema: Schema) -> float:
    valid = data.apply(lambda row: schema.validate(row), axis=1)
    return valid.sum() / len(data)
```

#### 3.2 Completeness (Completude)
**Definição:** Todos os dados necessários presentes
**Métrica:** 1 - null_rate
**Meta:** 99.9%+

```python
def measure_completeness(data: pd.DataFrame, required_fields: List[str]) -> float:
    null_rate = data[required_fields].isnull().sum().sum() / (len(data) * len(required_fields))
    return 1.0 - null_rate
```

#### 3.3 Consistency (Consistência)
**Definição:** Dados consistentes internamente
**Métrica:** 1 - duplicate_rate
**Meta:** 100%

```python
def measure_consistency(data: pd.DataFrame, unique_keys: List[str]) -> float:
    duplicate_rate = data[unique_keys].duplicated().sum() / len(data)
    return 1.0 - duplicate_rate
```

#### 3.4 Freshness (Atualidade)
**Definição:** Dados atualizados no prazo
**Métrica:** Latência média
**Meta:** <3 minutos

```python
def measure_freshness(data: pd.DataFrame, timestamp_field: str) -> float:
    now = datetime.now()
    avg_age_minutes = (now - data[timestamp_field]).mean().total_seconds() / 60
    return min(1.0, 3.0 / avg_age_minutes) if avg_age_minutes > 0 else 1.0
```

#### 3.5 Validity (Validade)
**Definição:** Dados em formato correto
**Métrica:** Format compliance rate
**Meta:** 99.9%+

```python
def measure_validity(data: pd.DataFrame, rules: Dict[str, Callable]) -> float:
    valid_counts = []
    for field, rule in rules.items():
        valid_counts.append(data[field].apply(rule).sum())
    return sum(valid_counts) / (len(data) * len(rules))
```

#### 3.6 Uniqueness (Unicidade)
**Definição:** Sem duplicatas
**Métrica:** Unique ratio
**Meta:** 100%

```python
def measure_uniqueness(data: pd.DataFrame, key_fields: List[str]) -> float:
    expected = len(data)
    actual = data[key_fields].drop_duplicates().shape[0]
    return actual / expected
```

### Score de Qualidade

```python
def calculate_quality_score() -> float:
    """Calcula score global de qualidade (0-100%)"""
    weights = {
        'accuracy': 0.25,
        'completeness': 0.20,
        'consistency': 0.15,
        'freshness': 0.15,
        'validity': 0.15,
        'uniqueness': 0.10
    }
    
    scores = {
        'accuracy': measure_accuracy(),
        'completeness': measure_completeness(),
        'consistency': measure_consistency(),
        'freshness': measure_freshness(),
        'validity': measure_validity(),
        'uniqueness': measure_uniqueness()
    }
    
    return sum(scores[dim] * weight for dim, weight in weights.items())

# Meta: ≥ 99.5%
```

---

## 👁️ Componente 4: Observabilidade (15%)

Mede a capacidade de monitorar e debugar o sistema.

### Métricas

#### 4.1 Metrics Coverage
```python
metrics_coverage = active_metrics / required_metrics
# Meta: 100% (20+ métricas)
```

#### 4.2 Dashboard Availability
```python
dashboard_availability = dashboards_working / total_dashboards
# Meta: 100%
```

#### 4.3 Alert Accuracy
```python
alert_accuracy = true_positives / (true_positives + false_positives)
# Meta: 95%+
```

#### 4.4 Log Completeness
```python
log_completeness = events_logged / total_events
# Meta: 100%
```

### Score de Observabilidade

```python
def calculate_observability_score() -> float:
    return (
        0.30 * metrics_coverage +
        0.25 * dashboard_availability +
        0.25 * alert_accuracy +
        0.20 * log_completeness
    )

# Meta: ≥ 99%
```

---

## 🔒 Componente 5: Segurança (15%)

Mede conformidade com requisitos de segurança e LGPD.

### Métricas

#### 5.1 LGPD Compliance
```python
lgpd_compliance = lgpd_requirements_met / total_lgpd_requirements
# Meta: 100%
```

#### 5.2 Masking Coverage
```python
masking_coverage = masked_pii_fields / total_pii_fields
# Meta: 100%
```

#### 5.3 Audit Log Completeness
```python
audit_completeness = audited_operations / sensitive_operations
# Meta: 100%
```

#### 5.4 Encryption Status
```python
encryption_status = encrypted_data / sensitive_data
# Meta: 100%
```

### Score de Segurança

```python
def calculate_security_score() -> float:
    return (
        0.35 * lgpd_compliance +
        0.25 * masking_coverage +
        0.25 * audit_completeness +
        0.15 * encryption_status
    )

# Meta: 100%
```

---

## 📊 Dashboard de Acurácia Global

### Painel Grafana

```json
{
  "dashboard": {
    "title": "Data Pipeline Accuracy Dashboard",
    "panels": [
      {
        "title": "Global Accuracy Score",
        "type": "gauge",
        "targets": [{
          "expr": "(
            0.20 * ingestion_score +
            0.25 * processing_score +
            0.25 * quality_score +
            0.15 * observability_score +
            0.15 * security_score
          )",
          "legendFormat": "Global Accuracy"
        }],
        "thresholds": "95,99",
        "colors": ["red", "yellow", "green"]
      },
      {
        "title": "Component Scores",
        "type": "bargauge",
        "targets": [
          {"expr": "ingestion_score", "legendFormat": "Ingestão"},
          {"expr": "processing_score", "legendFormat": "Processamento"},
          {"expr": "quality_score", "legendFormat": "Qualidade"},
          {"expr": "observability_score", "legendFormat": "Observabilidade"},
          {"expr": "security_score", "legendFormat": "Segurança"}
        ]
      },
      {
        "title": "Quality Dimensions",
        "type": "stat",
        "targets": [
          {"expr": "accuracy_score", "legendFormat": "Accuracy"},
          {"expr": "completeness_score", "legendFormat": "Completeness"},
          {"expr": "consistency_score", "legendFormat": "Consistency"},
          {"expr": "freshness_score", "legendFormat": "Freshness"},
          {"expr": "validity_score", "legendFormat": "Validity"},
          {"expr": "uniqueness_score", "legendFormat": "Uniqueness"}
        ]
      }
    ]
  }
}
```

---

## 🔍 Validação Automatizada

### Script de Validação

```python
#!/usr/bin/env python3
"""
Script para validar se pipeline está atingindo 99% de acurácia.
"""

from typing import Dict
import logging

logger = logging.getLogger(__name__)

class AccuracyValidator:
    """Valida acurácia do pipeline"""
    
    THRESHOLDS = {
        'global': 0.99,
        'ingestion': 0.995,
        'processing': 0.99,
        'quality': 0.995,
        'observability': 0.99,
        'security': 1.0
    }
    
    def validate_all(self) -> Dict[str, bool]:
        """Executa todas as validações"""
        results = {}
        
        # Calcular scores
        scores = {
            'ingestion': self.calculate_ingestion_score(),
            'processing': self.calculate_processing_score(),
            'quality': self.calculate_quality_score(),
            'observability': self.calculate_observability_score(),
            'security': self.calculate_security_score()
        }
        
        # Calcular score global
        scores['global'] = (
            0.20 * scores['ingestion'] +
            0.25 * scores['processing'] +
            0.25 * scores['quality'] +
            0.15 * scores['observability'] +
            0.15 * scores['security']
        )
        
        # Validar thresholds
        for component, score in scores.items():
            threshold = self.THRESHOLDS[component]
            passed = score >= threshold
            results[component] = passed
            
            status = "✅ PASSOU" if passed else "❌ FALHOU"
            logger.info(
                f"{component.upper()}: {score:.2%} (threshold: {threshold:.2%}) - {status}"
            )
        
        return results
    
    def generate_report(self, results: Dict[str, bool]) -> str:
        """Gera relatório de validação"""
        passed = all(results.values())
        
        report = f"""
# Relatório de Acurácia
Status: {'✅ APROVADO - 99%+ ATINGIDO!' if passed else '❌ REPROVADO - Correções necessárias'}

## Scores por Componente
{self._format_scores(results)}

## Conclusão
{'Pipeline está pronto para produção! 🎉' if passed else 'Pipeline precisa de melhorias antes de ir para produção.'}
"""
        return report

if __name__ == '__main__':
    validator = AccuracyValidator()
    results = validator.validate_all()
    report = validator.generate_report(results)
    
    print(report)
    
    # Exit code
    exit(0 if all(results.values()) else 1)
```

---

## ✅ Checklist Final

### Implementação
- [ ] Todas as métricas implementadas
- [ ] Prometheus exporters configurados
- [ ] Dashboards Grafana criados
- [ ] Alertas configurados
- [ ] Script de validação funcionando

### Validação
- [ ] Ingestão: ≥ 99.5%
- [ ] Processamento: ≥ 99%
- [ ] Qualidade: ≥ 99.5%
- [ ] Observabilidade: ≥ 99%
- [ ] Segurança: 100%
- [ ] **Global: ≥ 99%** ✅

### Documentação
- [ ] Métricas documentadas
- [ ] Thresholds definidos e justificados
- [ ] Dashboards documentados
- [ ] Runbook de troubleshooting

---

## 🎯 Meta Final

**Acurácia Global ≥ 99.0%**

Validada por:
- ✅ Testes automatizados
- ✅ Métricas em tempo real
- ✅ Dashboards de monitoramento
- ✅ Relatórios de qualidade

---

*Guia atualizado em Abril 2026*
