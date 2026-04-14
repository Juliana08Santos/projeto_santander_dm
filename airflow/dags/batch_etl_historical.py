"""
Airflow DAG - Batch ETL Historical Data
Pipeline de processamento batch para cargas históricas

Schedule: Diário às 2AM
Retries: 3
Timeout: 1 hora
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.utils.dates import days_ago
import sys
from pathlib import Path
import os

# Add project root to path (where src/ folder is located)
# /opt/airflow/dags/batch_etl_historical.py → /opt/airflow
project_root = Path(__file__).parent.parent  # 2 níveis acima
sys.path.insert(0, str(project_root))

from src.ingestion.batch_etl_pipeline import BatchETLPipeline, BatchConfig
from src.utils.logger import get_logger

logger = get_logger(__name__)


# Default args
default_args = {
    'owner': 'data_engineering',
    'depends_on_past': False,
    'email': ['alerts@empresa.com'],
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 3,
    'retry_delay': timedelta(minutes=5),
    'execution_timeout': timedelta(hours=1),
}

# DAG definition
dag = DAG(
    'batch_etl_historical',
    default_args=default_args,
    description='Batch ETL pipeline for historical data extraction',
    schedule_interval='0 2 * * *',  # Daily at 2AM
    start_date=days_ago(1),
    catchup=False,
    tags=['batch', 'etl', 'historical', 'stocks'],
)


def run_batch_etl(**context):
    """
    Executar pipeline batch ETL
    
    Args:
        context: Airflow context
    """
    execution_date = context['execution_date']
    
    logger.info(f"Starting batch ETL for execution date: {execution_date}")
    
    # Configure batch pipeline
    config = BatchConfig(
        tickers=['PETR4.SA', 'VALE3.SA', 'ITUB4.SA', 'BBDC4.SA', 'ABEV3.SA'],
        lookback_days=1,  # Process only yesterday's data in daily run
        parallel_workers=4,
        enable_checkpoint=True
    )
    
    # Run pipeline
    pipeline = BatchETLPipeline(config)
    metrics = pipeline.run()
    
    # Push metrics to XCom for monitoring
    context['task_instance'].xcom_push(key='total_records', value=metrics.total_records)
    context['task_instance'].xcom_push(key='processed_records', value=metrics.processed_records)
    context['task_instance'].xcom_push(key='duration_seconds', value=metrics.duration_seconds)
    
    logger.info(f"Batch ETL completed: {metrics.processed_records} records in {metrics.duration_seconds:.2f}s")
    
    return {
        'status': 'success',
        'total_records': metrics.total_records,
        'processed_records': metrics.processed_records,
        'duration_seconds': metrics.duration_seconds
    }


def validate_data_quality(**context):
    """
    Validar qualidade dos dados carregados
    
    Args:
        context: Airflow context
    """
    import pandas as pd
    from pathlib import Path
    
    # Get metrics from previous task
    ti = context['task_instance']
    total_records = ti.xcom_pull(task_ids='run_batch_etl', key='total_records')
    processed_records = ti.xcom_pull(task_ids='run_batch_etl', key='processed_records')
    
    logger.info(f"Validating data quality: {processed_records} records")
    
    # Check if we have data
    if processed_records == 0:
        raise ValueError("No records processed - data quality check failed")
    
    # Validate Bronze layer
    bronze_path = Path('data/bronze')
    bronze_files = list(bronze_path.glob('**/*.parquet'))
    
    if not bronze_files:
        raise ValueError("No files found in Bronze layer")
    
    # Sample validation: read one file and check schema
    sample_df = pd.read_parquet(bronze_files[0])
    
    required_cols = ['ticker', 'date', 'open', 'high', 'low', 'close', 'volume']
    missing_cols = [col for col in required_cols if col not in sample_df.columns]
    
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")
    
    logger.info(f"Data quality validation passed: {len(bronze_files)} files, {len(sample_df)} sample records")
    
    return {'status': 'passed', 'files_count': len(bronze_files)}


def send_metrics_to_prometheus(**context):
    """
    Enviar métricas para Prometheus
    
    Args:
        context: Airflow context
    """
    from prometheus_client import CollectorRegistry, Gauge, push_to_gateway
    
    ti = context['task_instance']
    total_records = ti.xcom_pull(task_ids='run_batch_etl', key='total_records')
    processed_records = ti.xcom_pull(task_ids='run_batch_etl', key='processed_records')
    duration = ti.xcom_pull(task_ids='run_batch_etl', key='duration_seconds')
    
    # Create metrics
    registry = CollectorRegistry()
    
    g_total = Gauge('batch_etl_total_records', 'Total records extracted', registry=registry)
    g_total.set(total_records)
    
    g_processed = Gauge('batch_etl_processed_records', 'Processed records', registry=registry)
    g_processed.set(processed_records)
    
    g_duration = Gauge('batch_etl_duration_seconds', 'Processing duration', registry=registry)
    g_duration.set(duration)
    
    # Push to Prometheus Pushgateway (if available)
    try:
        push_to_gateway('prometheus-pushgateway:9091', job='batch_etl', registry=registry)
        logger.info("Metrics pushed to Prometheus")
    except Exception as e:
        logger.warning(f"Failed to push metrics to Prometheus: {e}")
    
    return {'status': 'metrics_sent'}


# Task 1: Run batch ETL
task_run_batch = PythonOperator(
    task_id='run_batch_etl',
    python_callable=run_batch_etl,
    provide_context=True,
    dag=dag,
)

# Task 2: Validate data quality
task_validate = PythonOperator(
    task_id='validate_data_quality',
    python_callable=validate_data_quality,
    provide_context=True,
    dag=dag,
)

# Task 3: Send metrics
task_metrics = PythonOperator(
    task_id='send_metrics',
    python_callable=send_metrics_to_prometheus,
    provide_context=True,
    dag=dag,
)

# Task 4: Cleanup old files (keep last 90 days)
task_cleanup = BashOperator(
    task_id='cleanup_old_files',
    bash_command="""
    find data/bronze -name '*.parquet' -mtime +90 -delete
    find data/silver -name '*.parquet' -mtime +90 -delete
    echo "Cleanup completed"
    """,
    dag=dag,
)

# Define task dependencies
task_run_batch >> task_validate >> task_metrics >> task_cleanup
