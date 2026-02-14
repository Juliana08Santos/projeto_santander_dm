"""
Case Santander - Data Engineering Pipeline
Módulos reutilizáveis para extração, transformação e observabilidade de dados.
"""

from .pipeline_dados import DataPipeline
from .data_masking import DataMasker
from .observabilidade import ObservabilityMonitor, AlertLevel, Alert, PipelineMetrics

__version__ = "1.0.0"
__all__ = [
    "DataPipeline",
    "DataMasker",
    "ObservabilityMonitor",
    "AlertLevel",
    "Alert",
    "PipelineMetrics"
]
