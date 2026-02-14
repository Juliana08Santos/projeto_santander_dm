"""
DAG Airflow - Daily Batch Aggregation

Executa agregações diárias dos dados Gold:
- Consolidação de volatilidade por dia
- Ranking de ativos mais negociados
- Cálculo de médias móveis
- Export para MinIO (Parquet)

Schedule: 01:00 UTC diariamente
"""

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago
from datetime import datetime, timedelta
import pandas as pd
import os
from minio import Minio
import io

default_args = {
    'owner': 'data_engineer',
    'depends_on_past': False,
    'retries': 3,
    'retry_delay': timedelta(minutes=5),
    'email_on_failure': True,
    'email_on_retry': False,
}

dag = DAG(
    'daily_aggregation',
    default_args=default_args,
    description='Daily batch aggregation (Bronze->Silver->Gold)',
    schedule_interval='0 1 * * *',  # 01:00 daily
    start_date=days_ago(1),
    catchup=False,
    tags=['batch', 'etl', 'daily'],
)


def extract_from_kafka(**context):
    """
    Extrai dados acumulados do Kafka (últimas 24h)
    """
    from kafka import KafkaConsumer
    import json
    from datetime import datetime, timedelta
    
    consumer = KafkaConsumer(
        'stock-prices',
        bootstrap_servers='kafka:9092',
        auto_offset_reset='earliest',
        enable_auto_commit=False,
        consumer_timeout_ms=30000,
        value_deserializer=lambda x: json.loads(x.decode('utf-8'))
    )
    
    messages = []
    cutoff_time = datetime.now() - timedelta(hours=24)
    
    for message in consumer:
        data = message.value
        # Filtrar últimas 24h
        msg_time = datetime.fromisoformat(data.get('timestamp', '2020-01-01'))
        if msg_time >= cutoff_time:
            messages.append(data)
    
    consumer.close()
    
    # Salvar temporário
    df = pd.DataFrame(messages)
    output_path = '/opt/airflow/data/batch/bronze_daily.csv'
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    
    print(f"[OK] Extracted {len(messages)} records from Kafka")
    return output_path


def clean_and_validate(**context):
    """
    Limpa e valida dados (Silver layer)
    """
    ti = context['ti']
    input_path = ti.xcom_pull(task_ids='extract')
    
    df = pd.read_csv(input_path)
    
    # Limpar dados inválidos
    df_clean = df.dropna()
    df_clean = df_clean.drop_duplicates()
    
    # Validar preços positivos
    price_col = 'price' if 'price' in df_clean.columns else 'preco_fechamento'
    df_clean = df_clean[df_clean[price_col] > 0]
    
    # Salvar Silver
    output_path = '/opt/airflow/data/batch/silver_daily.csv'
    df_clean.to_csv(output_path, index=False)
    
    quality_score = len(df_clean) / len(df) * 100
    print(f"[OK] Quality: {quality_score:.2f}% ({len(df_clean)}/{len(df)} records)")
    
    return output_path


def aggregate_gold_metrics(**context):
    """
    Agrega métricas de negócio (Gold layer)
    """
    ti = context['ti']
    input_path = ti.xcom_pull(task_ids='clean')
    
    df = pd.read_csv(input_path)
    
    # Detectar coluna de preço
    price_col = 'price' if 'price' in df.columns else 'preco_fechamento'
    
    # Agregações por ticker
    aggregations = df.groupby('ticker').agg({
        price_col: ['mean', 'std', 'min', 'max', 'count'],
        'volume': 'sum'
    }).reset_index()
    
    aggregations.columns = ['ticker', 'preco_medio', 'std_dev', 'preco_min', 
                            'preco_max', 'num_cotacoes', 'volume_total']
    
    # Calcular volatilidade (CV%)
    aggregations['volatilidade'] = (
        aggregations['std_dev'] / aggregations['preco_medio'] * 100
    ).round(2)
    
    # Ranking
    aggregations = aggregations.sort_values('volatilidade', ascending=False)
    
    # Salvar Gold
    output_path = '/opt/airflow/data/batch/gold_daily.csv'
    aggregations.to_csv(output_path, index=False)
    
    print(f"[OK] Aggregated {len(aggregations)} tickers")
    print("\n[DESTAQUE] Top 3 volatilidade:")
    print(aggregations[['ticker', 'volatilidade']].head(3).to_string(index=False))
    
    return output_path


def export_to_minio(**context):
    """
    Exporta para MinIO (Parquet particionado por data)
    """
    ti = context['ti']
    gold_path = ti.xcom_pull(task_ids='aggregate')
    
    df = pd.read_csv(gold_path)
    
    # Data da execução
    execution_date = context['ds']  # YYYY-MM-DD
    
    # Converter para Parquet
    parquet_buffer = io.BytesIO()
    df.to_parquet(parquet_buffer, index=False, compression='snappy')
    parquet_buffer.seek(0)
    
    # Upload para MinIO
    minio_client = Minio(
        'minio:9000',
        access_key='minioadmin',
        secret_key='minioadmin',
        secure=False
    )
    
    # Criar bucket se não existir
    bucket = 'santander-gold'
    if not minio_client.bucket_exists(bucket):
        minio_client.make_bucket(bucket)
    
    # Path particionado: gold/dt=2026-02-13/daily_aggregation.parquet
    object_name = f"gold/dt={execution_date}/daily_aggregation.parquet"
    
    minio_client.put_object(
        bucket,
        object_name,
        parquet_buffer,
        len(parquet_buffer.getvalue()),
        content_type='application/octet-stream'
    )
    
    print(f"[OK] Exported to MinIO: s3://{bucket}/{object_name}")
    print(f"   Size: {len(parquet_buffer.getvalue()) / 1024:.2f} KB")
    
    return f"s3://{bucket}/{object_name}"


# Definir tasks
task_extract = PythonOperator(
    task_id='extract',
    python_callable=extract_from_kafka,
    dag=dag,
)

task_clean = PythonOperator(
    task_id='clean',
    python_callable=clean_and_validate,
    dag=dag,
)

task_aggregate = PythonOperator(
    task_id='aggregate',
    python_callable=aggregate_gold_metrics,
    dag=dag,
)

task_export = PythonOperator(
    task_id='export_minio',
    python_callable=export_to_minio,
    dag=dag,
)

# Pipeline
task_extract >> task_clean >> task_aggregate >> task_export
