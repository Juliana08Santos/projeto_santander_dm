"""
Batch ETL Pipeline - GAP-001
Pipeline de processamento em lote para cargas históricas e reprocessamento

Features:
- Extração histórica de dados
- Checkpoint incremental (retoma de onde parou)
- Processamento paralelo
- Retry automático com exponential backoff
- Métricas e observabilidade
- Tracing distribuído (GAP-006): Rastreamento E2E no Jaeger
"""

import logging
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import pandas as pd
import yfinance as yf
from dataclasses import dataclass

from src.config.batch_config import BatchConfig
from src.utils.logger import get_logger
from src.utils.resilience import retry_with_backoff

# Integração MinIO
from src.pipeline.minio_client import MinIOClient

# Observabilidade: Tracing Distribuído
from src.observability import trace_function, get_tracer, add_span_attributes

logger = get_logger(__name__)
tracer = get_tracer(__name__)


@dataclass
class BatchMetrics:
    """Métricas do processamento batch"""
    total_records: int = 0
    processed_records: int = 0
    failed_records: int = 0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration_seconds: float = 0.0
    records_per_second: float = 0.0
    
    def calculate_metrics(self):
        """Calcular métricas derivadas"""
        if self.start_time and self.end_time:
            self.duration_seconds = (self.end_time - self.start_time).total_seconds()
            if self.duration_seconds > 0:
                self.records_per_second = self.processed_records / self.duration_seconds


class CheckpointManager:
    """Gerenciador de checkpoint para retomar processamento"""
    
    def __init__(self, config: BatchConfig):
        self.config = config
        self.checkpoint_file = Path(config.bronze_path) / '.checkpoint' / 'batch_checkpoint.json'
        self.checkpoint_file.parent.mkdir(parents=True, exist_ok=True)
    
    def save_checkpoint(self, ticker: str, last_date: datetime) -> None:
        """Salvar checkpoint do processamento"""
        import json
        
        checkpoint = {
            'ticker': ticker,
            'last_date': last_date.isoformat(),
            'timestamp': datetime.now().isoformat()
        }
        
        with open(self.checkpoint_file, 'w') as f:
            json.dump(checkpoint, f, indent=2)
        
        logger.info(f"Checkpoint saved", extra={
            'ticker': ticker,
            'last_date': last_date.isoformat()
        })
    
    def load_checkpoint(self, ticker: str) -> Optional[datetime]:
        """Último checkpoint"""
        import json
        
        if not self.checkpoint_file.exists():
            return None
        
        try:
            with open(self.checkpoint_file, 'r') as f:
                checkpoint = json.load(f)
            
            if checkpoint.get('ticker') == ticker:
                last_date = datetime.fromisoformat(checkpoint['last_date'])
                logger.info(f"Checkpoint loaded", extra={
                    'ticker': ticker,
                    'last_date': last_date.isoformat()
                })
                return last_date
        except Exception as e:
            logger.warning(f"Failed to load checkpoint: {e}")
        
        return None


class BatchExtractor:
    """Extrator de dados históricos em lote"""
    
    def __init__(self, config: BatchConfig):
        self.config = config
        self.checkpoint_manager = CheckpointManager(config) if config.enable_checkpoint else None
    
    @trace_function(operation_name="batch.extract_ticker")
    @retry_with_backoff(max_attempts=3, initial_delay=2.0)
    def extract_ticker_data(
        self, 
        ticker: str, 
        start_date: datetime, 
        end_date: datetime
    ) -> pd.DataFrame:
        """
        Extrair dados históricos de um ticker
        
        Args:
            ticker: Código do ativo
            start_date: Data inicial
            end_date: Data final
        
        Returns:
            DataFrame com dados históricos
        """
        logger.info(f"Extracting data for {ticker}", extra={
            'ticker': ticker,
            'start_date': start_date.date().isoformat(),
            'end_date': end_date.date().isoformat()
        })
        
        try:
            # Download de dados usando yfinance
            data = yf.download(
                ticker,
                start=start_date,
                end=end_date,
                progress=False,
                threads=False
            )
            
            if data.empty:
                logger.warning(f"No data returned for {ticker}")
                return pd.DataFrame()
            
            # Achatar multi-index se presente
            if isinstance(data.columns, pd.MultiIndex):
                data.columns = data.columns.get_level_values(0)
            
            # Resetar índice para fazer Date uma coluna
            data = data.reset_index()
            
            # Adicionar coluna ticker
            data['ticker'] = ticker
            
            # Renomear colunas para minúsculas
            data.columns = [col.lower().replace(' ', '_') for col in data.columns]
            
            # Adicionar metadados
            data['extraction_timestamp'] = datetime.now()
            data['source'] = 'yahoo_finance_batch'
            
            logger.info(f"Extracted {len(data)} records for {ticker}")
            
            return data
            
        except Exception as e:
            logger.error(f"Failed to extract data for {ticker}: {e}")
            raise
    
    @trace_function(operation_name="batch.extract_all_parallel")
    def extract_all_tickers(self) -> Dict[str, pd.DataFrame]:
        """
        Extrair dados de todos os tickers em paralelo
        
        Returns:
            Dicionário {ticker: DataFrame}
        """
        results = {}
        
        # Usar ThreadPoolExecutor para paralelização
        with ThreadPoolExecutor(max_workers=self.config.parallel_workers) as executor:
            # Submeter tarefas
            future_to_ticker = {
                executor.submit(
                    self.extract_ticker_data,
                    ticker,
                    self.config.start_date,
                    self.config.end_date
                ): ticker
                for ticker in self.config.tickers
            }
            
            # Coletar resultados
            for future in as_completed(future_to_ticker):
                ticker = future_to_ticker[future]
                try:
                    data = future.result()
                    results[ticker] = data
                    
                    # Salvar checkpoint se habilitado
                    if self.checkpoint_manager and not data.empty:
                        last_date = pd.to_datetime(data['date']).max()
                        self.checkpoint_manager.save_checkpoint(ticker, last_date)
                        
                except Exception as e:
                    logger.error(f"Failed to extract {ticker}: {e}")
                    results[ticker] = pd.DataFrame()
        
        return results


class BatchTransformer:
    """Transformador de dados em lote"""
    
    def __init__(self, config: BatchConfig):
        self.config = config
    
    def transform(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Aplicar transformações nos dados
        
        Args:
            data: DataFrame bruto
        
        Returns:
            DataFrame transformado
        """
        if data.empty:
            return data
        
        logger.info(f"Transforming {len(data)} records")
        
        # Reset index para evitar problemas com índices duplicados
        data = data.reset_index(drop=True)
        
        # Debug: verificar estrutura
        logger.debug(f"DataFrame shape: {data.shape}, columns: {list(data.columns)}")
        
        # 1. Data quality: remover duplicatas
        data = data.drop_duplicates(subset=['ticker', 'date'])
        
        # 2. Data quality: remover valores nulos nas colunas críticas
        critical_cols = ['open', 'high', 'low', 'close', 'volume']
        data = data.dropna(subset=critical_cols)
        
        # Garantir que high, low são Series (não DataFrames)
        if isinstance(data['high'], pd.DataFrame):
            data = data.loc[:, ~data.columns.duplicated()]
        
        # 3. Feature engineering: adicionar métricas
        # Para pct_change funcionar, precisamos garantir que há dados suficientes
        if len(data) > 1:
            data['daily_return'] = data.groupby('ticker', group_keys=False)['close'].transform(lambda x: x.pct_change())
        else:
            data['daily_return'] = 0.0
        
        # Calcular price_range e avg_price de forma robusta
        try:
            data['price_range'] = data['high'].values - data['low'].values
            data['avg_price'] = (data['open'].values + data['close'].values) / 2
        except Exception as e:
            logger.error(f"Error calculating metrics: {e}. Using fallback method.")
            # Fallback: iterar por linhas
            data['price_range'] = [row['high'] - row['low'] for _, row in data.iterrows()]
            data['avg_price'] = [(row['open'] + row['close']) / 2 for _, row in data.iterrows()]
        
        # 4. Ordenar por data
        data = data.sort_values(['ticker', 'date'])
        
        # 5. Add processing timestamp
        data['processing_timestamp'] = datetime.now()
        data['layer'] = 'silver'
        
        logger.info(f"Transformation complete: {len(data)} records")
        
        return data


class BatchLoader:
    """Carregador de dados em lote"""
    
    def __init__(self, config: BatchConfig):
        self.config = config
        
        # Inicializar cliente MinIO
        self.minio_client = None
        try:
            # Use Docker DNS resolution if running in container
            from src.config.settings import MinIOConfig
            minio_config = MinIOConfig()
            
            # Override endpoint for Docker environment
            if not minio_config.ENDPOINT.startswith('localhost'):
                # Já configurado corretamente
                pass
            else:
                # Running in Docker, use container name
                import socket
                hostname = socket.gethostname()
                if 'airflow' in hostname or 'docker' in hostname:
                    minio_config.ENDPOINT = 'minio:9000'
            
            self.minio_client = MinIOClient(config=minio_config)
            self.minio_client.connect()
            
            # Ensure buckets exist
            self.minio_client.ensure_buckets({
                'bronze': 'santander-bronze',
                'silver': 'santander-silver',
                'gold': 'santander-gold'
            }, enable_versioning=False)
            
            logger.info("MinIO client initialized successfully")
        except Exception as e:
            logger.warning(f"MinIO not available: {e}. Saving only to local filesystem.")
            self.minio_client = None
    
    def load_to_bronze(self, ticker: str, data: pd.DataFrame) -> Path:
        """
        Carregar dados na camada Bronze
        
        Args:
            ticker: Código do ativo
            data: DataFrame a carregar
        
        Returns:
            Path do arquivo salvo
        """
        if data.empty:
            logger.warning(f"No data to load for {ticker}")
            return None
        
        # Create bronze path
        bronze_path = Path(self.config.bronze_path)
        bronze_path.mkdir(parents=True, exist_ok=True)
        
        # Partition by date
        date_str = datetime.now().strftime('%Y-%m-%d')
        file_path = bronze_path / f"dt={date_str}" / f"{ticker}_batch.parquet"
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Save as Parquet (local)
        data.to_parquet(file_path, compression='snappy', index=False)
        
        # Upload to MinIO
        if self.minio_client:
            try:
                minio_path = f"bronze/dt={date_str}/{ticker}_batch.parquet"
                with open(file_path, 'rb') as f:
                    self.minio_client.client.put_object(
                        'santander-bronze',
                        minio_path,
                        f,
                        file_path.stat().st_size,
                        content_type='application/octet-stream'
                    )
                logger.info(f"Uploaded to MinIO: s3://santander-bronze/{minio_path}")
            except Exception as e:
                logger.error(f"Failed to upload to MinIO: {e}")
        
        logger.info(f"Loaded {len(data)} records to Bronze", extra={
            'ticker': ticker,
            'path': str(file_path),
            'size_mb': file_path.stat().st_size / 1024 / 1024
        })
        
        return file_path
    
    def load_to_silver(self, ticker: str, data: pd.DataFrame) -> Path:
        """
        Carregar dados transformados na camada Silver
        
        Args:
            ticker: Código do ativo
            data: DataFrame transformado
        
        Returns:
            Path do arquivo salvo
        """
        if data.empty:
            return None
        
        # Create silver path
        silver_path = Path(self.config.silver_path)
        silver_path.mkdir(parents=True, exist_ok=True)
        
        # Partition by date
        date_str = datetime.now().strftime('%Y-%m-%d')
        file_path = silver_path / f"dt={date_str}" / f"{ticker}_batch.parquet"
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Save as Parquet (local)
        data.to_parquet(file_path, compression='snappy', index=False)
        
        # Upload to MinIO
        if self.minio_client:
            try:
                minio_path = f"silver/dt={date_str}/{ticker}_batch.parquet"
                with open(file_path, 'rb') as f:
                    self.minio_client.client.put_object(
                        'santander-silver',
                        minio_path,
                        f,
                        file_path.stat().st_size,
                        content_type='application/octet-stream'
                    )
                logger.info(f"Uploaded to MinIO: s3://santander-silver/{minio_path}")
            except Exception as e:
                logger.error(f"Failed to upload to MinIO: {e}")
        
        logger.info(f"Loaded {len(data)} records to Silver", extra={
            'ticker': ticker,
            'path': str(file_path)
        })
        
        return file_path


class BatchETLPipeline:
    """Pipeline ETL completo em lote"""
    
    def __init__(self, config: Optional[BatchConfig] = None):
        self.config = config or BatchConfig()
        self.config.validate()
        
        self.extractor = BatchExtractor(self.config)
        self.transformer = BatchTransformer(self.config)
        self.loader = BatchLoader(self.config)
        
        self.metrics = BatchMetrics()
    
    def run(self) -> BatchMetrics:
        """
        Executar pipeline ETL completo
        
        Returns:
            Métricas do processamento
        """
        self.metrics.start_time = datetime.now()
        
        logger.info("Starting Batch ETL Pipeline", extra={
            'tickers': self.config.tickers,
            'start_date': self.config.start_date.date().isoformat(),
            'end_date': self.config.end_date.date().isoformat()
        })
        
        try:
            # 1. EXTRACT
            logger.info("Phase 1/3: Extraction")
            raw_data = self.extractor.extract_all_tickers()
            
            total_extracted = sum(len(df) for df in raw_data.values())
            logger.info(f"Extraction complete: {total_extracted} total records")
            
            # 2. TRANSFORM & LOAD
            logger.info("Phase 2/3: Transformation")
            logger.info("Phase 3/3: Loading")
            
            for ticker, data in raw_data.items():
                if data.empty:
                    self.metrics.failed_records += 1
                    continue
                
                # Transform
                transformed_data = self.transformer.transform(data)
                
                # Load to Bronze
                self.loader.load_to_bronze(ticker, data)
                
                # Load to Silver
                self.loader.load_to_silver(ticker, transformed_data)
                
                self.metrics.processed_records += len(transformed_data)
            
            self.metrics.total_records = total_extracted
            self.metrics.end_time = datetime.now()
            self.metrics.calculate_metrics()
            
            logger.info("Batch ETL Pipeline completed successfully", extra={
                'total_records': self.metrics.total_records,
                'processed_records': self.metrics.processed_records,
                'duration_seconds': self.metrics.duration_seconds,
                'records_per_second': self.metrics.records_per_second
            })
            
            return self.metrics
            
        except Exception as e:
            logger.error(f"Batch ETL Pipeline failed: {e}", exc_info=True)
            self.metrics.end_time = datetime.now()
            self.metrics.calculate_metrics()
            raise


# CLI Interface
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Batch ETL Pipeline')
    parser.add_argument('--tickers', nargs='+', help='List of tickers')
    parser.add_argument('--days', type=int, default=90, help='Lookback days')
    parser.add_argument('--workers', type=int, default=4, help='Parallel workers')
    
    args = parser.parse_args()
    
    # Create config
    config = BatchConfig(
        tickers=args.tickers,
        lookback_days=args.days,
        parallel_workers=args.workers
    )
    
    # Run pipeline
    pipeline = BatchETLPipeline(config)
    metrics = pipeline.run()
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"BATCH ETL PIPELINE - SUMMARY")
    print(f"{'='*60}")
    print(f"Total Records:     {metrics.total_records:,}")
    print(f"Processed Records: {metrics.processed_records:,}")
    print(f"Failed Records:    {metrics.failed_records:,}")
    print(f"Duration:          {metrics.duration_seconds:.2f}s")
    print(f"Throughput:        {metrics.records_per_second:.2f} records/s")
    print(f"{'='*60}\n")
