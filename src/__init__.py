"""
Case Santander - Data Engineering Pipeline
Módulos reutilizáveis para extração, transformação e observabilidade de dados.
"""

from .data_pipeline import DataPipeline
from .data_masking import DataMasking
from .continuous_polling import ContinuousPolling
from .observability import ObservabilityMonitor, AlertLevel, Alert, PipelineMetrics

__version__ = "1.0.0"
__all__ = [
    "DataPipeline",
    "DataMasking", 
    "ContinuousPolling",
    "ObservabilityMonitor",
    "AlertLevel",
    "Alert",
    "PipelineMetrics"
]
