"""
Protocols para abstrair componentes da pipeline.

Este módulo define interfaces (protocols) que permitem:
- Trocar implementações facilmente (ex: MinIO -> S3)
- Facilitar testes com mocks
- Garantir contratos via type checking
"""

from typing import Protocol, Optional, Dict, Any, List
from io import BytesIO
import pandas as pd


class StorageClient(Protocol):
    """
    Protocol para clientes de armazenamento (MinIO, S3, etc).
    
    Define interface mínima para upload/download de arquivos Parquet.
    """
    
    def connect(self) -> None:
        """Estabelece conexão com o storage."""
        ...
    
    def disconnect(self) -> None:
        """Encerra conexão com o storage."""
        ...
    
    def upload_parquet(
        self,
        bucket: str,
        object_name: str,
        parquet_buffer: BytesIO,
        metadata: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Upload de arquivo Parquet.
        
        Args:
            bucket: Nome do bucket
            object_name: Path do objeto (ex: bronze/2024-01-01/data.parquet)
            parquet_buffer: Buffer com dados Parquet
            metadata: Metadados customizados
            
        Returns:
            Dict com informações do upload (size, etag, etc)
        """
        ...
    
    def download_parquet(self, bucket: str, object_name: str) -> pd.DataFrame:
        """
        Download de arquivo Parquet.
        
        Args:
            bucket: Nome do bucket
            object_name: Path do objeto
            
        Returns:
            DataFrame com os dados
        """
        ...
    
    def list_objects(
        self,
        bucket: str,
        prefix: str = "",
        recursive: bool = True
    ) -> List[str]:
        """
        Lista objetos no bucket.
        
        Args:
            bucket: Nome do bucket
            prefix: Filtro de prefixo (ex: "bronze/2024-01-01/")
            recursive: Se True, lista recursivamente
            
        Returns:
            Lista de paths de objetos
        """
        ...
    
    def __enter__(self):
        """Suporte a context manager."""
        ...
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Cleanup automático ao sair do context."""
        ...


class DataProcessor(Protocol):
    """
    Protocol para processadores de dados (Bronze, Silver, Gold).
    
    Define interface unificada para transformações de camadas.
    """
    
    def process(
        self,
        messages: List[Dict[str, Any]],
        execution_date: str,
        **kwargs
    ) -> pd.DataFrame:
        """
        Processa dados de uma camada.
        
        Args:
            messages: Lista de mensagens para processar
            execution_date: Data de execução (formato YYYY-MM-DD)
            **kwargs: Argumentos específicos do processador
            
        Returns:
            DataFrame processado
            
        Raises:
            DataProcessingError: Se houver erro no processamento
            EmptyDataError: Se não houver dados para processar
        """
        ...


class MessageBroker(Protocol):
    """
    Protocol para brokers de mensagens (Kafka, RabbitMQ, etc).
    
    Define interface para consumo de mensagens.
    """
    
    def connect(self) -> None:
        """Estabelece conexão com o broker."""
        ...
    
    def close(self) -> None:
        """Encerra conexão com o broker."""
        ...
    
    def consume_messages(
        self,
        max_messages: int,
        batch_size: int = 1000,
        callback: Optional[Any] = None
    ) -> List[Dict[str, Any]]:
        """
        Consome mensagens do broker.
        
        Args:
            max_messages: Número máximo de mensagens
            batch_size: Tamanho do lote
            callback: Função callback opcional
            
        Returns:
            Lista de mensagens consumidas
        """
        ...
    
    def __enter__(self):
        """Suporte a context manager."""
        ...
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Cleanup automático ao sair do context."""
        ...
