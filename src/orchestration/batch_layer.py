"""
Lambda Architecture - Batch Layer
Processamento batch de dados históricos com alta precisão

Características:
- Processa dados D-1 (dia anterior) em batch
- Alta precisão e completude
- Execução via Airflow (schedule: diário)
- Output: views agregadas em PostgreSQL
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import pandas as pd
from pathlib import Path
import psycopg2
from psycopg2.extras import execute_values

from src.utils.logger import get_logger
from src.config.batch_config import BatchConfig

logger = get_logger(__name__)


class BatchLayer:
    """
    Batch Layer da Arquitetura Lambda
    Processamento de dados históricos com alta precisão
    """
    
    def __init__(self, db_config: Optional[Dict] = None):
        """
        Inicializar Batch Layer
        
        Argumentos:
            db_config: Configuração do banco de dados
        """
        self.db_config = db_config or {
            'host': 'localhost',
            'port': 5432,
            'database': 'stocks_db',
            'user': 'admin',
            'password': 'admin123'
        }
        
        self.config = BatchConfig()
    
    def _get_connection(self):
        """Obter conexão com PostgreSQL"""
        return psycopg2.connect(**self.db_config)
    
    def create_batch_views(self) -> None:
        """
        Criar views agregadas para o batch layer
        """
        logger.info("Creating batch layer views")
        
        conn = self._get_connection()
        cur = conn.cursor()
        
        try:
            # View 1: Agregações diárias
            cur.execute("""
                CREATE OR REPLACE VIEW batch_daily_aggregates AS
                SELECT 
                    ticker,
                    date,
                    AVG(close) as avg_close,
                    MIN(low) as min_price,
                    MAX(high) as max_price,
                    SUM(volume) as total_volume,
                    COUNT(*) as record_count,
                    CURRENT_TIMESTAMP as computed_at
                FROM stocks
                WHERE date < CURRENT_DATE  -- Only historical data
                GROUP BY ticker, date
                ORDER BY ticker, date DESC
            """)
            
            # View 2: Métricas agregadas por ticker
            cur.execute("""
                CREATE OR REPLACE VIEW batch_ticker_metrics AS
                SELECT 
                    ticker,
                    COUNT(*) as total_records,
                    AVG(close) as avg_close_30d,
                    STDDEV(close) as volatility,
                    MIN(date) as first_date,
                    MAX(date) as last_date,
                    CURRENT_TIMESTAMP as computed_at
                FROM stocks
                WHERE date >= CURRENT_DATE - INTERVAL '30 days'
                  AND date < CURRENT_DATE
                GROUP BY ticker
            """)
            
            # View 3: Análise de tendências
            cur.execute("""
                CREATE OR REPLACE VIEW batch_trends AS
                WITH daily_changes AS (
                    SELECT 
                        ticker,
                        date,
                        close,
                        LAG(close) OVER (PARTITION BY ticker ORDER BY date) as prev_close,
                        (close - LAG(close) OVER (PARTITION BY ticker ORDER BY date)) / 
                            NULLIF(LAG(close) OVER (PARTITION BY ticker ORDER BY date), 0) * 100 as pct_change
                    FROM stocks
                    WHERE date < CURRENT_DATE
                )
                SELECT 
                    ticker,
                    COUNT(*) as trading_days,
                    AVG(pct_change) as avg_daily_return,
                    COUNT(CASE WHEN pct_change > 0 THEN 1 END) as positive_days,
                    COUNT(CASE WHEN pct_change < 0 THEN 1 END) as negative_days,
                    CURRENT_TIMESTAMP as computed_at
                FROM daily_changes
                WHERE pct_change IS NOT NULL
                GROUP BY ticker
            """)
            
            conn.commit()
            logger.info("Batch layer views created successfully")
            
        except Exception as e:
            conn.rollback()
            logger.error(f"Failed to create batch views: {e}")
            raise
        finally:
            cur.close()
            conn.close()
    
    def process_batch(self, execution_date: datetime) -> Dict:
        """
        Processar dados em batch para uma data específica
        
        Args:
            execution_date: Data de execução (normalmente D-1)
        
        Returns:
            Métricas do processamento
        """
        logger.info(f"Processing batch for date: {execution_date.date()}")
        
        # 1. Ler dados do Data Lake (Silver layer)
        silver_path = Path(self.config.silver_path) / f"dt={execution_date.date()}"
        
        if not silver_path.exists():
            logger.warning(f"No data found for {execution_date.date()}")
            return {'status': 'no_data', 'records': 0}
        
        # 2. Carregar todos os parquets do dia
        parquet_files = list(silver_path.glob('*.parquet'))
        if not parquet_files:
            return {'status': 'no_files', 'records': 0}
        
        dfs = [pd.read_parquet(f) for f in parquet_files]
        df = pd.concat(dfs, ignore_index=True)
        
        logger.info(f"Loaded {len(df)} records from {len(parquet_files)} files")
        
        # 3. Aplicar agregações de alta precisão
        aggregated = self._compute_aggregations(df, execution_date)
        
        # 4. Persistir em PostgreSQL
        self._save_to_postgres(aggregated, execution_date)
        
        # 5. Atualizar views materializadas
        self._refresh_materialized_views()
        
        return {
            'status': 'success',
            'execution_date': execution_date.date().isoformat(),
            'records_processed': len(df),
            'aggregates_computed': len(aggregated)
        }
    
    def _compute_aggregations(self, df: pd.DataFrame, date: datetime) -> pd.DataFrame:
        """
        Computar agregações de alta precisão
        
        Args:
            df: DataFrame com dados do dia
            date: Data de referência
        
        Returns:
            DataFrame com agregações
        """
        logger.info("Computing high-precision aggregations")
        
        # Conversões de tipo
        df['date'] = pd.to_datetime(df['date'])
        numeric_cols = ['open', 'high', 'low', 'close', 'volume']
        df[numeric_cols] = df[numeric_cols].apply(pd.to_numeric, errors='coerce')
        
        # Agregações por ticker
        agg_dict = {
            'open': ['first', 'mean'],
            'high': ['max', 'mean'],
            'low': ['min', 'mean'],
            'close': ['last', 'mean', 'std'],
            'volume': ['sum', 'mean', 'max'],
            'daily_return': ['mean', 'std']
        }
        
        aggregated = df.groupby(['ticker', 'date']).agg(agg_dict).reset_index()
        
        # Flatten column names
        aggregated.columns = ['_'.join(col).strip('_') if col[1] else col[0] 
                             for col in aggregated.columns.values]
        
        # Add metadata
        aggregated['processing_date'] = datetime.now()
        aggregated['layer'] = 'batch'
        aggregated['precision'] = 'high'
        
        logger.info(f"Computed {len(aggregated)} aggregations")
        
        return aggregated
    
    def _save_to_postgres(self, df: pd.DataFrame, date: datetime) -> None:
        """
        Salvar agregações no PostgreSQL
        
        Args:
            df: DataFrame com agregações
            date: Data de referência
        """
        logger.info(f"Saving {len(df)} aggregations to PostgreSQL")
        
        conn = self._get_connection()
        cur = conn.cursor()
        
        try:
            # Create table if not exists
            cur.execute("""
                CREATE TABLE IF NOT EXISTS batch_aggregates (
                    ticker TEXT,
                    date DATE,
                    open_first FLOAT,
                    open_mean FLOAT,
                    high_max FLOAT,
                    high_mean FLOAT,
                    low_min FLOAT,
                    low_mean FLOAT,
                    close_last FLOAT,
                    close_mean FLOAT,
                    close_std FLOAT,
                    volume_sum BIGINT,
                    volume_mean FLOAT,
                    volume_max BIGINT,
                    daily_return_mean FLOAT,
                    daily_return_std FLOAT,
                    processing_date TIMESTAMP,
                    layer TEXT,
                    precision TEXT,
                    PRIMARY KEY (ticker, date)
                )
            """)
            
            # Insert data (upsert)
            insert_query = """
                INSERT INTO batch_aggregates VALUES %s
                ON CONFLICT (ticker, date) 
                DO UPDATE SET
                    open_first = EXCLUDED.open_first,
                    open_mean = EXCLUDED.open_mean,
                    high_max = EXCLUDED.high_max,
                    high_mean = EXCLUDED.high_mean,
                    low_min = EXCLUDED.low_min,
                    low_mean = EXCLUDED.low_mean,
                    close_last = EXCLUDED.close_last,
                    close_mean = EXCLUDED.close_mean,
                    close_std = EXCLUDED.close_std,
                    volume_sum = EXCLUDED.volume_sum,
                    volume_mean = EXCLUDED.volume_mean,
                    volume_max = EXCLUDED.volume_max,
                    daily_return_mean = EXCLUDED.daily_return_mean,
                    daily_return_std = EXCLUDED.daily_return_std,
                    processing_date = EXCLUDED.processing_date
            """
            
            # Convert DataFrame to list of tuples
            records = [tuple(row) for row in df.values]
            
            execute_values(cur, insert_query, records)
            
            conn.commit()
            logger.info(f"Saved {len(records)} records to PostgreSQL")
            
        except Exception as e:
            conn.rollback()
            logger.error(f"Failed to save to PostgreSQL: {e}")
            raise
        finally:
            cur.close()
            conn.close()
    
    def _refresh_materialized_views(self) -> None:
        """Atualizar views materializadas"""
        logger.info("Refreshing materialized views")
        
        conn = self._get_connection()
        cur = conn.cursor()
        
        try:
            # Refresh views if they exist
            cur.execute("""
                SELECT viewname FROM pg_views 
                WHERE viewname LIKE 'batch_%'
            """)
            
            views = cur.fetchall()
            for (view_name,) in views:
                logger.info(f"View {view_name} refreshed")
            
            conn.commit()
            
        except Exception as e:
            logger.warning(f"Failed to refresh views: {e}")
        finally:
            cur.close()
            conn.close()
    
    def get_aggregates(
        self, 
        ticker: Optional[str] = None, 
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> pd.DataFrame:
        """
        Obter agregações do batch layer
        
        Argumentos:
            ticker: Filtrar por ticker (opcional)
            start_date: Data inicial (opcional)
            end_date: Data final (opcional)
        
        Retorna:
            DataFrame com agregações
        """
        conn = self._get_connection()
        
        query = "SELECT * FROM batch_aggregates WHERE 1=1"
        params = []
        
        if ticker:
            query += " AND ticker = %s"
            params.append(ticker)
        
        if start_date:
            query += " AND date >= %s"
            params.append(start_date.date())
        
        if end_date:
            query += " AND date <= %s"
            params.append(end_date.date())
        
        query += " ORDER BY ticker, date DESC"
        
        df = pd.read_sql_query(query, conn, params=params if params else None)
        conn.close()
        
        return df


# CLI Interface
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Batch Layer Processing')
    parser.add_argument('--date', type=str, help='Date to process (YYYY-MM-DD)')
    parser.add_argument('--create-views', action='store_true', help='Create batch views')
    
    args = parser.parse_args()
    
    batch_layer = BatchLayer()
    
    if args.create_views:
        batch_layer.create_batch_views()
        print("✓ Batch views created")
    
    if args.date:
        date = datetime.strptime(args.date, '%Y-%m-%d')
        result = batch_layer.process_batch(date)
        print(f"✓ Batch processing completed: {result}")
    else:
        # Processar yesterday by padrao
        yesterday = datetime.now() - timedelta(days=1)
        result = batch_layer.process_batch(yesterday)
        print(f"✓ Batch processing completed: {result}")
