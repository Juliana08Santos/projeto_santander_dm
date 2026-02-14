"""
Multi-Format Data Extraction Framework
=======================================

Sistema de extração de dados de múltiplas fontes e formatos.

Fontes suportadas:
- CSV (local, S3, HTTP)
- SQL Databases (PostgreSQL, MySQL, SQL Server)
- NoSQL (MongoDB, Elasticsearch)
- REST APIs (generic)

Autor: Equipe Santander Data Engineering
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
import pandas as pd
from enum import Enum


class SourceType(Enum):
    """Tipos de fontes de dados suportadas"""
    CSV = "csv"
    SQL = "sql"
    NOSQL = "nosql"
    API = "api"


class BaseExtractor(ABC):
    """
    Interface base para extractors.
    
    Todos os extractors devem implementar:
    - extract(): Retorna DataFrame com os dados extraídos
    - validate_config(): Valida configuração antes da extração
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Args:
            config: Configuração específica do extractor
        """
        self.config = config
        self.validate_config()
    
    @abstractmethod
    def extract(self) -> pd.DataFrame:
        """
        Extrai dados da fonte configurada.
        
        Returns:
            DataFrame com os dados extraídos
            
        Raises:
            ExtractionError: Em caso de falha na extração
        """
        pass
    
    @abstractmethod
    def validate_config(self) -> None:
        """
        Valida configuração do extractor.
        
        Raises:
            ValueError: Se configuração inválida
        """
        pass
    
    def get_metadata(self) -> Dict[str, Any]:
        """
        Retorna metadados sobre a extração.
        
        Returns:
            Dict com informações sobre fonte, timestamp, etc.
        """
        return {
            "source_type": self.__class__.__name__,
            "config": self.config
        }


class ExtractionError(Exception):
    """Exception raised durante extração de dados"""
    pass


class ExtractorFactory:
    """
    Factory para criar extractors baseado no tipo de fonte.
    
    Usage:
        extractor = ExtractorFactory.create(
            source_type=SourceType.CSV,
            config={"path": "data.csv"}
        )
        df = extractor.extract()
    """
    
    _extractors = {}
    
    @classmethod
    def register(cls, source_type: SourceType, extractor_class):
        """
        Registra um novo extractor.
        
        Args:
            source_type: Tipo de fonte
            extractor_class: Classe do extractor
        """
        cls._extractors[source_type] = extractor_class
    
    @classmethod
    def create(cls, source_type: SourceType, config: Dict[str, Any]) -> BaseExtractor:
        """
        Cria extractor apropriado baseado no tipo.
        
        Args:
            source_type: Tipo de fonte (CSV, SQL, NoSQL, API)
            config: Configuração do extractor
            
        Returns:
            Instância do extractor apropriado
            
        Raises:
            ValueError: Se source_type não suportado
        """
        if source_type not in cls._extractors:
            raise ValueError(
                f"Source type '{source_type}' não suportado. "
                f"Opções: {list(cls._extractors.keys())}"
            )
        
        extractor_class = cls._extractors[source_type]
        return extractor_class(config)
    
    @classmethod
    def list_supported_sources(cls) -> List[SourceType]:
        """Retorna lista de fontes suportadas"""
        return list(cls._extractors.keys())


# Singleton global factory
factory = ExtractorFactory()


def get_extractor_factory() -> ExtractorFactory:
    """Retorna instância global do factory"""
    return factory
