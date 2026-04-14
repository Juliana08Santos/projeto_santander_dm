"""
Case Santander - Data Engineering Pipeline
Módulos reutilizáveis para extração, transformação e observabilidade de dados.
"""

# Processamento
from .processing.data_pipeline import DataPipeline
from .processing.quality import DataQualityChecker

# Segurança
from .security.masking import DataMasker

# Observabilidade
from .observability.monitor import ObservabilityMonitor, AlertLevel, Alert, PipelineMetrics

# Ingestão
from .ingestion.streaming import StockDataProducer, StockDataConsumer

__version__ = "1.0.0"
__all__ = [
    "DataPipeline",
    "DataMasker",
    "DataQualityChecker",
    "ObservabilityMonitor",
    "AlertLevel",
    "Alert",
    "PipelineMetrics",
    "StockDataProducer",
    "StockDataConsumer"
]
