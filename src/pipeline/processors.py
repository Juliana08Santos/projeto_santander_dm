"""
Data Pipeline Processors (Bronze, Silver, Gold)

Responsavel por transformar dados entre as camadas do Data Lake.
Cada processor implementa uma etapa especifica do pipeline ETL.
"""
import pandas as pd
from typing import Dict, Optional, Tuple, List, Any
from io import BytesIO
from datetime import datetime

from src.config.settings import PipelineConfig
from src.storage.parquet_writer import ParquetWriter
from src.pipeline.exceptions import PriceColumnNotFoundError, EmptyDataError

# ===== CONSTANTES =====
DATE_COLUMN = 'dt'
PRICE_COLUMN_CANDIDATES = ['price', 'preco_fechamento', 'preco', 'close']
QUALITY_THRESHOLD_PERCENT = 70.0
MIN_PRICE_VALUE = 0.0


class BronzeProcessor:
    """Processa dados brutos para camada Bronze (raw data ingestion)."""
    
    def __init__(self):
        self.parquet_writer = ParquetWriter()
    
    def process(self, messages: List[Dict[str, Any]], execution_date: str) -> Tuple[pd.DataFrame, BytesIO]:
        """
        Converte mensagens Kafka brutas em DataFrame Parquet.
        
        Args:
            messages: Mensagens do Kafka (formato JSON deserializado)
            execution_date: Data de particao (formato: YYYY-MM-DD)
            
        Returns:
            Tupla contendo:
            - DataFrame com dados brutos
            - Buffer binario com arquivo Parquet
            
        Raises:
            ValueError: Se parâmetros inválidos
            TypeError: Se tipos incorretos
        """
        # Validar parâmetros
        if messages is None:
            raise ValueError("messages não pode ser None")
        
        if not isinstance(messages, list):
            raise TypeError(
                f"messages deve ser lista, recebido: {type(messages).__name__}"
            )
        
        if not messages:
            raise ValueError("messages não pode ser vazio")
        
        if not execution_date or not isinstance(execution_date, str):
            raise ValueError("execution_date deve ser string não-vazia")
        
        # Validar formato de data (YYYY-MM-DD)
        try:
            datetime.strptime(execution_date, '%Y-%m-%d')
        except ValueError as e:
            raise ValueError(
                f"execution_date deve estar no formato YYYY-MM-DD, recebido: '{execution_date}'"
            ) from e
        
        df = pd.DataFrame(messages)
        df = self._add_partition_column(df, execution_date)
        buffer = self.parquet_writer.write_to_buffer(
            df,
            metadata={
                'layer': 'bronze',
                'execution_date': execution_date,
                'record_count': str(len(df))
            }
        )
        
        return df, buffer
    
    def _add_partition_column(self, df: pd.DataFrame, execution_date: str) -> pd.DataFrame:
        """Adiciona coluna de particao para organizacao no data lake."""
        df[DATE_COLUMN] = execution_date
        return df


class SilverProcessor:
    """Limpa e valida dados para camada Silver (cleansed data)."""
    
    def __init__(self):
        self.parquet_writer = ParquetWriter()
    
    def process(self, df_bronze: pd.DataFrame) -> Tuple[pd.DataFrame, BytesIO, Dict[str, Any]]:
        """
        Limpa e valida dados da camada Bronze.
        
        Aplicada transformacoes:
        - Remove valores nulos em colunas criticas
        - Remove registros duplicados
        - Valida precos positivos
        - Calcula metricas de qualidade
        
        Args:
            df_bronze: DataFrame da camada Bronze (dados brutos)
            
        Returns:
            Tupla contendo:
            - DataFrame limpo
            - Buffer Parquet
            - Metricas de qualidade dos dados
            
        Raises:
            ValueError: Se nenhuma coluna de preco for encontrada
        """
        df = df_bronze.copy()
        original_row_count = len(df_bronze)
        
        price_col = self._detect_price_column(df)
        if not price_col:
            raise PriceColumnNotFoundError(
                available_columns=list(df.columns)
            )
        
        df = self._remove_critical_nulls(df, price_col)
        df = self._remove_duplicates(df)
        df = self._validate_positive_prices(df, price_col)
        
        quality_metrics = self._calculate_quality_metrics(
            df, df_bronze, original_row_count
        )
        buffer = self.parquet_writer.write_to_buffer(
            df,
            metadata={
                'layer': 'silver',
                'quality_score': str(quality_metrics['quality_score']),
                'valid_rows': str(quality_metrics['valid_rows'])
            }
        )
        
        return df, buffer, quality_metrics
    
    def _detect_price_column(self, df: pd.DataFrame) -> Optional[str]:
        """Detecta coluna de preco baseado em nomes comuns."""
        for candidate in PRICE_COLUMN_CANDIDATES:
            if candidate in df.columns:
                return candidate
        
        return self._fallback_to_first_numeric_column(df)
    
    def _fallback_to_first_numeric_column(self, df: pd.DataFrame) -> Optional[str]:
        """Retorna primeira coluna numerica como fallback."""
        numeric_cols = df.select_dtypes(include=['float64', 'int64']).columns
        return numeric_cols[0] if len(numeric_cols) > 0 else None
    
    def _remove_critical_nulls(self, df: pd.DataFrame, price_col: str) -> pd.DataFrame:
        """Remove linhas com valores nulos em colunas criticas."""
        critical_columns = [
            col for col in ['ticker', price_col, 'timestamp'] 
            if col in df.columns
        ]
        return df.dropna(subset=critical_columns)
    
    def _remove_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove registros duplicados."""
        return df.drop_duplicates()
    
    def _validate_positive_prices(self, df: pd.DataFrame, price_col: str) -> pd.DataFrame:
        """Filtra apenas precos maiores que zero."""
        return df[df[price_col] > MIN_PRICE_VALUE]
    
    def _calculate_quality_metrics(
        self,
        df_clean: pd.DataFrame, 
        df_original: pd.DataFrame, 
        original_count: int
    ) -> Dict[str, Any]:
        """Calcula metricas de qualidade dos dados."""
        valid_count = len(df_clean)
        invalid_count = original_count - valid_count
        quality_score = (valid_count / original_count * 100) if original_count > 0 else 0.0
        
        return {
            'valid_rows': valid_count,
            'invalid_rows': invalid_count,
            'quality_score': quality_score,
            'nulls': int(df_original.isnull().sum().sum())
        }


class GoldProcessor:
    """Aggregate data for Gold layer"""
    
    def __init__(self):
        self.parquet_writer = ParquetWriter()
    
    def process(self, df_silver: pd.DataFrame, price_col: str, execution_date: str) -> Tuple[pd.DataFrame, BytesIO]:
        """
        Aggregate Silver data by ticker
        
        Argumentos:
            df_silver: Cleaned Silver DataFrame
            price_col: Name of price column
            execution_date: Partition date
            
        Retorna:
            Tuple of (aggregated DataFrame, Parquet buffer)
        """
        # Agregar por ticker
        df_gold = df_silver.groupby('ticker').agg({
            price_col: ['mean', 'std', 'min', 'max', 'count'],
            'volume': 'sum'
        }).reset_index()
        
        df_gold.columns = ['ticker', 'preco_medio', 'std_dev', 'preco_min', 
                           'preco_max', 'num_cotacoes', 'volume_total']
        
        # Calcular volatility (Coefficient of Variation %)
        df_gold['volatilidade'] = (df_gold['std_dev'] / df_gold['preco_medio'] * 100).round(2)
        df_gold['dt'] = execution_date
        
        # Ordenar por volatilidade decrescente
        df_gold = df_gold.sort_values('volatilidade', ascending=False)
        
        # Converter to Parquet
        buffer = self.parquet_writer.write_to_buffer(
            df_gold,
            metadata={
                'layer': 'gold',
                'execution_date': execution_date,
                'ticker_count': str(len(df_gold))
            }
        )
        
        return df_gold, buffer
