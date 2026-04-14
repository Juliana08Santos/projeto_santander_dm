"""
Base Abstract Extractor

Define interface comum para todos os extractors.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any
import pandas as pd
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class BaseExtractor(ABC):
    """
    Classe base abstrata para todos os extractors.
    
    Todos os extractors concretos devem implementar o método extract().
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Args:
            config: Configurações específicas do extractor
        """
        self.config = config or {}
        self.extraction_metadata = {
            'extractor_type': self.__class__.__name__,
            'extraction_timestamp': None,
            'records_extracted': 0,
            'extraction_duration_seconds': 0,
            'source': None
        }
    
    @abstractmethod
    def extract(self, source_config: Dict[str, Any]) -> pd.DataFrame:
        """
        Extrai dados da fonte especificada.
        
        Args:
            source_config: Configurações específicas da fonte
            
        Returns:
            pd.DataFrame com dados extraídos
            
        Raises:
            ValueError: Se configuração inválida
            ConnectionError: Se falha na conexão
        """
        pass
    
    def _start_extraction(self, source: str):
        """Inicializa métricas de extração"""
        self.extraction_metadata['extraction_timestamp'] = datetime.now().isoformat()
        self.extraction_metadata['source'] = source
        self._extraction_start_time = datetime.now()
        logger.info(f"Starting extraction from {source}")
    
    def _end_extraction(self, df: pd.DataFrame):
        """Finaliza métricas de extração"""
        extraction_duration = (datetime.now() - self._extraction_start_time).total_seconds()
        self.extraction_metadata['extraction_duration_seconds'] = round(extraction_duration, 2)
        self.extraction_metadata['records_extracted'] = len(df)
        
        # Evita divisão por zero em extrações muito rápidas
        records_per_sec = len(df) / extraction_duration if extraction_duration > 0 else len(df)
        
        logger.info(
            f"Extraction completed: {len(df)} records in {extraction_duration:.2f}s "
            f"({records_per_sec:.0f} records/sec)"
        )
    
    def get_metadata(self) -> Dict[str, Any]:
        """Retorna metadados da última extração"""
        return self.extraction_metadata.copy()
    
    def validate_dataframe(self, df: pd.DataFrame, required_columns: list = None) -> bool:
        """
        Valida DataFrame extraído.
        
        Args:
            df: DataFrame a validar
            required_columns: Lista de colunas obrigatórias
            
        Returns:
            True se válido
            
        Raises:
            ValueError: Se validação falhar
        """
        if df is None or df.empty:
            raise ValueError("DataFrame is empty")
        
        if required_columns:
            missing_cols = set(required_columns) - set(df.columns)
            if missing_cols:
                raise ValueError(f"Missing required columns: {missing_cols}")
        
        return True
