# Quality Metrics - Framework para 99%+ Acurácia

## Introdução

Atingir 99%+ de acurácia em pipelines de dados requer medição rigorosa e contínua de múltiplas dimensões de qualidade.

## As 6 Dimensões de Qualidade de Dados

### 1. **Accuracy** (Precisão)
Dados refletem corretamente a realidade.

**Métricas:**
- Schema validation rate
- Type correctness rate
- Range validation rate
- Business rule compliance

**Como Medir:**
```python
def measure_accuracy(data: pd.DataFrame, schema: Schema) -> float:
    """Mede acurácia dos dados contra schema esperado"""
    total_records = len(data)
    valid_records = 0
    
    for _, row in data.iterrows():
        try:
            schema.validate(row)
            valid_records += 1
        except ValidationError:
            pass
    
    return valid_records / total_records

# Meta: 99.5%+
```

**Best Practices:**
- Use Pydantic para validação de schema em tempo de ingestão
- Implemente Great Expectations para regras de negócio
- Adicione validações customizadas para domínio específico

### 2. **Completeness** (Completude)
Todos os dados necessários estão presentes.

**Métricas:**
- Null rate por campo
- Missing value rate
- Coverage ratio

**Como Medir:**
```python
def measure_completeness(data: pd.DataFrame, required_fields: List[str]) -> Dict[str, float]:
    """Mede completude por campo"""
    completeness = {}
    
    for field in required_fields:
        null_rate = data[field].isnull().sum() / len(data)
        completeness[field] = 1.0 - null_rate
    
    return completeness

# Meta: 99.9%+ para campos críticos
```

**Best Practices:**
- Defina campos obrigatórios explicitamente
- Implemente defaults inteligentes onde apropriado
- Alerte sobre degradação de completeness

### 3. **Consistency** (Consistência)
Dados são consistentes internamente e entre sistemas.

**Métricas:**
- Duplicate rate
- Referential integrity violations
- Cross-system consistency

**Como Medir:**
```python
def measure_consistency(data: pd.DataFrame, key_fields: List[str]) -> Dict[str, float]:
    """Mede consistência dos dados"""
    metrics = {}
    
    # Duplicates
    duplicates = data[key_fields].duplicated().sum()
    metrics['duplicate_rate'] = duplicates / len(data)
    
    # Referential integrity (se aplicável)
    # ...
    
    return metrics

# Meta: 0% duplicatas, 100% integridade referencial
```

**Best Practices:**
- Use hash-based deduplication
- Implemente foreign key checks
- Mantenha idempotência em processamentos

### 4. **Timeliness/Freshness** (Atualidade)
Dados estão disponíveis quando necessários.

**Métricas:**
- Data latency (end-to-end)
- Staleness (idade dos dados)
- SLA compliance

**Como Medir:**
```python
from datetime import datetime, timedelta

def measure_freshness(data: pd.DataFrame, timestamp_field: str) -> Dict[str, float]:
    """Mede freshness dos dados"""
    now = datetime.now()
    avg_age = (now - data[timestamp_field]).mean()
    max_age = (now - data[timestamp_field]).max()
    
    return {
        'avg_age_minutes': avg_age.total_seconds() / 60,
        'max_age_minutes': max_age.total_seconds() / 60,
        'sla_compliance': (max_age < timedelta(minutes=5))
    }

# Meta: <3 minutos de latência média
```

**Best Practices:**
- Monitore latência end-to-end continuamente
- Implemente alertas para SLA violations
- Otimize gargalos no pipeline

### 5. **Validity** (Validade)
Dados estão em formato correto e dentro de ranges esperados.

**Métricas:**
- Format compliance rate
- Range validation rate
- Regex pattern match rate

**Como Medir:**
```python
def measure_validity(data: pd.DataFrame, rules: Dict[str, Callable]) -> Dict[str, float]:
    """Mede validade dos dados contra regras"""
    validity = {}
    
    for field, rule in rules.items():
        valid_count = data[field].apply(rule).sum()
        validity[field] = valid_count / len(data)
    
    return validity

# Exemplo de regras
rules = {
    'email': lambda x: bool(re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', str(x))),
    'price': lambda x: 0 < x < 1_000_000,
    'volume': lambda x: x >= 0
}

# Meta: 99.9%+
```

**Best Practices:**
- Defina ranges de validação baseados em análise histórica
- Use regex para validação de formatos
- Implemente validações estatísticas (outlier detection)

### 6. **Uniqueness** (Unicidade)
Não há duplicatas indesejadas.

**Métricas:**
- Duplicate rate
- Unique key violations
- Identity resolution accuracy

**Como Medir:**
```python
def measure_uniqueness(data: pd.DataFrame, unique_keys: List[str]) -> float:
    """Mede unicidade por chave única"""
    expected_unique = len(data)
    actual_unique = data[unique_keys].drop_duplicates().shape[0]
    
    return actual_unique / expected_unique

# Meta: 100%
```

## Frameworks e Ferramentas

### 1. **Great Expectations**
```python
# Exemplo de expectativas
import great_expectations as gx

suite = gx.get_context().create_expectation_suite("stock_data_suite")

# Completeness
suite.expect_column_values_to_not_be_null("ticker")
suite.expect_column_values_to_not_be_null("price")

# Validity
suite.expect_column_values_to_be_between("price", min_value=0, max_value=100000)
suite.expect_column_values_to_match_regex("ticker", regex=r'^[A-Z]{4,6}\.SA$')

# Uniqueness
suite.expect_column_values_to_be_unique("order_id")

# Consistency
suite.expect_column_values_to_be_in_set("status", ["PENDING", "COMPLETED", "FAILED"])
```

### 2. **DeepChecks**
```python
from deepchecks.tabular import Suite
from deepchecks.tabular.checks import *

# Suite de validação
suite = Suite(
    "Data Quality Suite",
    DataDuplicates(),
    MixedDataTypes(),
    StringMismatch(),
    MixedNulls(),
    DataInfo(),
    ColumnsInfo()
)

result = suite.run(dataset=train_df)
```

### 3. **Pandas Profiling**
```python
from ydata_profiling import ProfileReport

# Gerar relatório automático
profile = ProfileReport(df, title="Data Quality Report")
profile.to_file("quality_report.html")
```

## Implementação no Projeto Santander

### DataQualityChecker
```python
from typing import Dict, List
from dataclasses import dataclass
import pandas as pd

@dataclass
class QualityMetrics:
    accuracy: float
    completeness: float
    consistency: float
    freshness: float
    validity: float
    uniqueness: float
    
    @property
    def overall_score(self) -> float:
        """Score ponderado de qualidade"""
        weights = {
            'accuracy': 0.25,
            'completeness': 0.20,
            'consistency': 0.15,
            'freshness': 0.15,
            'validity': 0.15,
            'uniqueness': 0.10
        }
        
        return sum(
            getattr(self, dim) * weight
            for dim, weight in weights.items()
        )

class DataQualityChecker:
    """Validador de qualidade para dados do pipeline"""
    
    def __init__(self, config: QualityConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
    
    def check_all_dimensions(self, data: pd.DataFrame) -> QualityMetrics:
        """Executa todas as validações de qualidade"""
        return QualityMetrics(
            accuracy=self._check_accuracy(data),
            completeness=self._check_completeness(data),
            consistency=self._check_consistency(data),
            freshness=self._check_freshness(data),
            validity=self._check_validity(data),
            uniqueness=self._check_uniqueness(data)
        )
    
    def validate_threshold(self, metrics: QualityMetrics) -> bool:
        """Valida se métricas atendem threshold de 99%"""
        if metrics.overall_score < 0.99:
            self.logger.warning(
                f"Quality score {metrics.overall_score:.2%} below 99% threshold"
            )
            return False
        return True
```

## Monitoramento Contínuo

### Prometheus Metrics
```python
from prometheus_client import Gauge

data_quality_score = Gauge(
    'data_quality_score',
    'Overall data quality score',
    ['layer', 'dimension']
)

# Exportar métricas
def export_quality_metrics(metrics: QualityMetrics, layer: str):
    for dimension in ['accuracy', 'completeness', 'consistency', 
                      'freshness', 'validity', 'uniqueness']:
        score = getattr(metrics, dimension)
        data_quality_score.labels(layer=layer, dimension=dimension).set(score)
```

### Grafana Alerts
```yaml
# config/monitoring/alerts/data_quality_alerts.yml
groups:
  - name: data_quality
    interval: 1m
    rules:
      - alert: DataQualityDegraded
        expr: data_quality_score{dimension="accuracy"} < 0.99
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Data quality degraded for {{ $labels.layer }}"
          description: "{{ $labels.dimension }} is {{ $value }}, expected > 0.99"
      
      - alert: DataQualityCritical
        expr: data_quality_score < 0.95
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Critical data quality issue"
          description: "Quality score dropped to {{ $value }}"
```

## Checklist para 99%+ Acurácia

- [ ] Implementar validação de todas as 6 dimensões
- [ ] Integrar Great Expectations com 50+ expectativas
- [ ] Configurar DeepChecks para validação contínua
- [ ] Exportar métricas para Prometheus
- [ ] Criar dashboards de qualidade no Grafana
- [ ] Configurar alertas para degradação
- [ ] Executar profiling automático diário
- [ ] Documentar baselines de qualidade
- [ ] Implementar testes automatizados de qualidade
- [ ] Realizar auditoria mensal de métricas

## Resultado Esperado

✅ **Overall Quality Score: 99.0%+**
- Accuracy: 99.5%+
- Completeness: 99.9%+
- Consistency: 100%
- Freshness: <3 min latency
- Validity: 99.9%+
- Uniqueness: 100%

---

*Framework baseado em ISO 8000, DAMA-DMBOK e práticas da indústria*
