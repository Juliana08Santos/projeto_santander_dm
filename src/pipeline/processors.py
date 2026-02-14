"""
Data Pipeline Processors (Bronze, Silver, Gold)
"""
import pandas as pd
from typing import Dict, Optional, Tuple
from io import BytesIO
from datetime import datetime

from src.config.settings import PipelineConfig


class BronzeProcessor:
    """Process raw data into Bronze layer"""
    
    @staticmethod
    def process(messages: list, execution_date: str) -> Tuple[pd.DataFrame, BytesIO]:
        """
        Convert raw messages to Parquet DataFrame
        
        Args:
            messages: List of raw Kafka messages
            execution_date: Partition date (YYYY-MM-DD)
            
        Returns:
            Tuple of (DataFrame, Parquet BytesIO buffer)
        """
        df = pd.DataFrame(messages)
        df['dt'] = execution_date
        
        # Convert to Parquet
        buffer = BytesIO()
        df.to_parquet(buffer, index=False, compression=PipelineConfig.PARQUET_COMPRESSION)
        
        return df, buffer


class SilverProcessor:
    """Clean and validate data for Silver layer"""
    
    @staticmethod
    def process(df_bronze: pd.DataFrame) -> Tuple[pd.DataFrame, BytesIO, Dict]:
        """
        Clean and validate Bronze data
        
        Args:
            df_bronze: Raw Bronze DataFrame
            
        Returns:
            Tuple of (cleaned DataFrame, Parquet buffer, quality metrics)
        """
        df = df_bronze.copy()
        
        # Detect price column dynamically
        price_col = SilverProcessor._detect_price_column(df)
        
        if not price_col:
            raise ValueError("Nenhuma coluna de preço encontrada no DataFrame")
        
        # Remove critical nulls
        critical_cols = [c for c in ['ticker', price_col, 'timestamp'] if c in df.columns]
        df = df.dropna(subset=critical_cols)
        
        # Remove duplicates
        df = df.drop_duplicates()
        
        # Validate positive prices
        df = df[df[price_col] > 0]
        
        # Calculate quality metrics
        quality = {
            'valid_rows': len(df),
            'invalid_rows': len(df_bronze) - len(df),
            'quality_score': (len(df) / len(df_bronze) * 100) if len(df_bronze) > 0 else 0,
            'nulls': int(df_bronze.isnull().sum().sum())
        }
        
        # Convert to Parquet
        buffer = BytesIO()
        df.to_parquet(buffer, index=False, compression=PipelineConfig.PARQUET_COMPRESSION)
        
        return df, buffer, quality
    
    @staticmethod
    def _detect_price_column(df: pd.DataFrame) -> Optional[str]:
        """Detect price column from common names"""
        for col in ['price', 'preco_fechamento', 'preco', 'close']:
            if col in df.columns:
                return col
        
        # Fallback to first numeric column
        numeric_cols = df.select_dtypes(include=['float64', 'int64']).columns
        return numeric_cols[0] if len(numeric_cols) > 0 else None


class GoldProcessor:
    """Aggregate data for Gold layer"""
    
    @staticmethod
    def process(df_silver: pd.DataFrame, price_col: str, execution_date: str) -> Tuple[pd.DataFrame, BytesIO]:
        """
        Aggregate Silver data by ticker
        
        Args:
            df_silver: Cleaned Silver DataFrame
            price_col: Name of price column
            execution_date: Partition date
            
        Returns:
            Tuple of (aggregated DataFrame, Parquet buffer)
        """
        # Aggregate by ticker
        df_gold = df_silver.groupby('ticker').agg({
            price_col: ['mean', 'std', 'min', 'max', 'count'],
            'volume': 'sum'
        }).reset_index()
        
        df_gold.columns = ['ticker', 'preco_medio', 'std_dev', 'preco_min', 
                           'preco_max', 'num_cotacoes', 'volume_total']
        
        # Calculate volatility (Coefficient of Variation %)
        df_gold['volatilidade'] = (df_gold['std_dev'] / df_gold['preco_medio'] * 100).round(2)
        df_gold['dt'] = execution_date
        
        # Sort by volatility descending
        df_gold = df_gold.sort_values('volatilidade', ascending=False)
        
        # Convert to Parquet
        buffer = BytesIO()
        df_gold.to_parquet(buffer, index=False, compression=PipelineConfig.PARQUET_COMPRESSION)
        
        return df_gold, buffer
