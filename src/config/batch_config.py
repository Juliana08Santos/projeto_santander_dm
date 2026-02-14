"""
Batch ETL Configuration
Configurações para pipeline de processamento em lote
"""

import os
from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime, timedelta


@dataclass
class BatchConfig:
    """Configuração do pipeline batch"""
    
    # Data sources
    source_type: str = os.getenv('BATCH_SOURCE_TYPE', 'yahoo_finance')
    tickers: List[str] = None
    
    # Time range
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    lookback_days: int = int(os.getenv('BATCH_LOOKBACK_DAYS', '90'))
    
    # Processing
    batch_size: int = int(os.getenv('BATCH_SIZE', '1000'))
    parallel_workers: int = int(os.getenv('BATCH_WORKERS', '4'))
    
    # Checkpoint
    enable_checkpoint: bool = os.getenv('BATCH_CHECKPOINT_ENABLED', 'true').lower() == 'true'
    checkpoint_table: str = os.getenv('BATCH_CHECKPOINT_TABLE', 'batch_checkpoint')
    
    # Storage
    bronze_path: str = os.getenv('BATCH_BRONZE_PATH', 'data/bronze')
    silver_path: str = os.getenv('BATCH_SILVER_PATH', 'data/silver')
    gold_path: str = os.getenv('BATCH_GOLD_PATH', 'data/gold')
    
    # Performance
    max_retries: int = int(os.getenv('BATCH_MAX_RETRIES', '3'))
    retry_delay: int = int(os.getenv('BATCH_RETRY_DELAY', '5'))
    timeout_seconds: int = int(os.getenv('BATCH_TIMEOUT', '3600'))
    
    def __post_init__(self):
        """Initialize default values"""
        if self.tickers is None:
            self.tickers = ['PETR4.SA', 'VALE3.SA', 'ITUB4.SA', 'BBDC4.SA', 'ABEV3.SA']
        
        if self.start_date is None:
            self.start_date = datetime.now() - timedelta(days=self.lookback_days)
        
        if self.end_date is None:
            self.end_date = datetime.now()
    
    def validate(self) -> None:
        """Validate configuration"""
        if self.start_date >= self.end_date:
            raise ValueError(f"start_date ({self.start_date}) must be before end_date ({self.end_date})")
        
        if self.batch_size <= 0:
            raise ValueError(f"batch_size must be positive, got {self.batch_size}")
        
        if self.parallel_workers <= 0:
            raise ValueError(f"parallel_workers must be positive, got {self.parallel_workers}")
        
        if not self.tickers:
            raise ValueError("tickers list cannot be empty")


# Default configuration instance
DEFAULT_BATCH_CONFIG = BatchConfig()
