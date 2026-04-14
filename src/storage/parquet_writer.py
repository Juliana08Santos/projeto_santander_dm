"""
Parquet Writer Utility - Centraliza serialização Parquet

Problemas resolvidos:
- Código duplicado em Bronze/Silver/Gold processors
- Configurações de performance espalhadas
- Falta de validação de entrada
- Sem metadata customizado

Features:
- Configurações otimizadas centralizadas
- Validação de DataFrame antes de escrever
- Metadata customizado (layer, pipeline_id, date)
- Compressão configurável
- Row groups otimizados para queries
"""
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from io import BytesIO
import pandas as pd
import pyarrow.parquet as pq
import pyarrow as pa

from src.config.settings import PipelineConfig
from src.utils import get_logger
from src.pipeline.exceptions import DataProcessingError, EmptyDataError

logger = get_logger(__name__)


@dataclass(frozen=True)
class ParquetWriteOptions:
    """
    Opções de escrita Parquet otimizadas para data lakes.
    
    Valores padrão baseados em:
    - Databricks best practices
    - Benchmarks de performance com datasets de 100k+ linhas
    - Balance entre compressão e velocidade de query
    """
    compression: str = 'snappy'  # Balance ideal: ~30% compressão, rápido
    index: bool = False  # Evita overhead - índices não necessários em Parquet
    row_group_size: int = 100_000  # 100k linhas por row group (otimizado para queries)
    engine: str = 'pyarrow'  # PyArrow é 2-5x mais rápido que fastparquet
    partition_cols: Optional[list] = None  # Para particionamento Hive-style
    
    # Metadata padrão
    default_metadata: Dict[str, str] = field(default_factory=lambda: {
        'writer': 'santander-pipeline',
        'format_version': '2.0'
    })


class ParquetWriter:
    """
    Utilitário para serialização Parquet otimizada.
    
    Centraliza configurações de performance e adiciona
    validações para evitar erros silenciosos.
    
    Example:
        writer = ParquetWriter()
        
        buffer = writer.write_to_buffer(
            df,
            metadata={
                'layer': 'bronze',
                'execution_date': '2026-02-22',
                'pipeline_id': 'abc123'
            }
        )
        
        # Customizar opções
        custom_writer = ParquetWriter(
            ParquetWriteOptions(compression='gzip', row_group_size=50_000)
        )
    """
    
    def __init__(self, options: Optional[ParquetWriteOptions] = None):
        self.options = options or ParquetWriteOptions()
        logger.debug(
            "ParquetWriter initialized",
            extra={'extra_data': {
                'compression': self.options.compression,
                'row_group_size': self.options.row_group_size
            }}
        )
    
    def write_to_buffer(
        self,
        df: pd.DataFrame,
        metadata: Optional[Dict[str, str]] = None,
        validate: bool = True
    ) -> BytesIO:
        """
        Serializa DataFrame para Parquet em memória.
        
        Validações aplicadas (se validate=True):
        - DataFrame não pode estar vazio
        - Colunas não podem ter nomes duplicados
        - Tipos de dados devem ser serializáveis
        
        Args:
            df: DataFrame para serializar
            metadata: Metadata customizado (layer, pipeline_id, date, etc)
            validate: Executar validações antes de escrever
            
        Returns:
            BytesIO buffer com dados Parquet (posicionado no início)
            
        Raises:
            EmptyDataError: Se DataFrame estiver vazio
            DataProcessingError: Se validação falhar
        """
        if validate:
            self._validate_dataframe(df)
        
        logger.debug(
            f"Writing DataFrame to Parquet",
            extra={'extra_data': {
                'rows': len(df),
                'cols': len(df.columns),
                'size_mb': round(df.memory_usage(deep=True).sum() / 1024**2, 2)
            }}
        )
        
        buffer = BytesIO()
        
        try:
            # Escrever com configurações otimizadas
            df.to_parquet(
                buffer,
                engine=self.options.engine,
                compression=self.options.compression,
                index=self.options.index,
                partition_cols=self.options.partition_cols,
                row_group_size=self.options.row_group_size
            )
            
            # Adicionar metadata customizado se fornecido
            if metadata:
                buffer = self._add_custom_metadata(buffer, metadata)
            
            buffer.seek(0)  # Reset para leitura
            
            logger.debug(
                "Parquet write successful",
                extra={'extra_data': {
                    'buffer_size_kb': round(len(buffer.getvalue()) / 1024, 2),
                    'compression_ratio': round(
                        df.memory_usage(deep=True).sum() / len(buffer.getvalue()), 2
                    )
                }}
            )
            
            return buffer
            
        except Exception as e:
            logger.error(
                "Failed to write Parquet",
                extra={'extra_data': {'error': str(e)}},
                exc_info=True
            )
            raise DataProcessingError(
                f"Falha ao serializar DataFrame para Parquet: {e}"
            ) from e
    
    def _validate_dataframe(self, df: pd.DataFrame) -> None:
        """
        Valida DataFrame antes de escrever.
        
        Raises:
            EmptyDataError: Se DataFrame estiver vazio
            DataProcessingError: Se colunas duplicadas ou tipos inválidos
        """
        # Validar não-vazio
        if df.empty:
            raise EmptyDataError(
                layer="unknown",
                expected_min_rows=1
            )
        
        # Validar colunas únicas
        if len(df.columns) != len(set(df.columns)):
            duplicates = [
                col for col in df.columns 
                if list(df.columns).count(col) > 1
            ]
            raise DataProcessingError(
                f"DataFrame tem colunas duplicadas: {duplicates}"
            )
        
        # Validar tipos serializáveis
        unsupported_types = []
        for col in df.columns:
            dtype = str(df[col].dtype)
            if dtype == 'object':
                # Verificar se são strings (OK) ou objetos complexos (problema)
                sample = df[col].dropna().iloc[0] if not df[col].dropna().empty else None
                if sample is not None and not isinstance(sample, (str, int, float, bool)):
                    unsupported_types.append(f"{col} ({type(sample).__name__})")
        
        if unsupported_types:
            raise DataProcessingError(
                f"Colunas com tipos não serializáveis: {', '.join(unsupported_types)}"
            )
        
        logger.debug("DataFrame validation passed")
    
    def _add_custom_metadata(
        self,
        buffer: BytesIO,
        metadata: Dict[str, str]
    ) -> BytesIO:
        """
        Adiciona metadata customizado ao arquivo Parquet.
        
        Metadata é armazenado no schema do Parquet e pode ser
        lido por ferramentas como Spark, Athena, etc.
        
        Args:
            buffer: Buffer com Parquet existente
            metadata: Dict com pares chave-valor (strings)
            
        Returns:
            Novo buffer com metadata adicionado
        """
        try:
            buffer.seek(0)
            table = pq.read_table(buffer)
            
            # Merge metadata existente + novo + padrão
            existing_metadata = table.schema.metadata or {}
            merged_metadata = {
                **self.options.default_metadata,
                **{k.encode(): v.encode() for k, v in metadata.items()}
            }
            
            # Preservar metadata PyArrow existente
            for key, value in existing_metadata.items():
                if key not in merged_metadata:
                    merged_metadata[key] = value
            
            # Criar nova tabela com metadata atualizado
            new_schema = table.schema.with_metadata(merged_metadata)
            new_table = table.cast(new_schema)
            
            # Escrever de volta
            new_buffer = BytesIO()
            pq.write_table(
                new_table,
                new_buffer,
                compression=self.options.compression,
                row_group_size=self.options.row_group_size
            )
            new_buffer.seek(0)
            
            logger.debug(
                "Custom metadata added to Parquet",
                extra={'extra_data': {'metadata_keys': list(metadata.keys())}}
            )
            
            return new_buffer
            
        except Exception as e:
            logger.warning(
                f"Failed to add custom metadata: {e}. Returning original buffer."
            )
            buffer.seek(0)
            return buffer
    
    def get_compression_stats(self, df: pd.DataFrame, buffer: BytesIO) -> Dict[str, Any]:
        """
        Calcula estatísticas de compressão.
        
        Útil para monitorar eficiência de storage e otimizar configurações.
        
        Args:
            df: DataFrame original
            buffer: Buffer Parquet resultante
            
        Returns:
            Dict com estatísticas de compressão
        """
        original_size_bytes = df.memory_usage(deep=True).sum()
        compressed_size_bytes = len(buffer.getvalue())
        compression_ratio = original_size_bytes / compressed_size_bytes if compressed_size_bytes > 0 else 0
        
        return {
            'original_size_mb': round(original_size_bytes / 1024**2, 2),
            'compressed_size_mb': round(compressed_size_bytes / 1024**2, 2),
            'compression_ratio': round(compression_ratio, 2),
            'space_saved_percent': round((1 - 1/compression_ratio) * 100, 2) if compression_ratio > 0 else 0,
            'compression_algorithm': self.options.compression
        }
