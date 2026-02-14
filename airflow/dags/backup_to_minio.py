"""
DAG Airflow - Backup to MinIO

Executa backup incremental de dados:
- Bronze (raw Kafka), Silver (clean), Gold (aggregated)
- Compressão Snappy
- Particionamento temporal (dt=YYYY-MM-DD)
- Retenção: 90 dias

Schedule: 06:00 UTC diariamente
"""

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago
from datetime import datetime, timedelta
import pandas as pd
import os
from minio import Minio
import io
import glob

default_args = {
    'owner': 'data_engineer',
    'depends_on_past': False,
    'retries': 3,
    'retry_delay': timedelta(minutes=5),
    'email_on_failure': True,
}

dag = DAG(
    'backup_to_minio',
    default_args=default_args,
    description='Daily backup to MinIO (Bronze/Silver/Gold)',
    schedule_interval='0 6 * * *',  # 06:00 daily
    start_date=days_ago(1),
    catchup=False,
    tags=['backup', 'storage'],
)


def backup_layer(layer_name: str, input_path: str, bucket: str, **context):
    """
    Faz backup de uma camada (Bronze/Silver/Gold) para MinIO
    """
    execution_date = context['ds']  # YYYY-MM-DD
    
    # Ler CSV
    df = pd.read_csv(input_path)
    
    # Adicionar coluna de partição
    df['dt'] = execution_date
    
    # Converter para Parquet
    parquet_buffer = io.BytesIO()
    df.to_parquet(parquet_buffer, index=False, compression='snappy')
    parquet_buffer.seek(0)
    
    # Conectar MinIO
    minio_client = Minio(
        'minio:9000',
        access_key='minioadmin',
        secret_key='minioadmin',
        secure=False
    )
    
    # Criar bucket se não existir
    if not minio_client.bucket_exists(bucket):
        minio_client.make_bucket(bucket)
    
    # Path particionado
    object_name = f"{layer_name}/dt={execution_date}/data.parquet"
    
    # Upload
    minio_client.put_object(
        bucket,
        object_name,
        parquet_buffer,
        len(parquet_buffer.getvalue()),
        content_type='application/octet-stream'
    )
    
    size_kb = len(parquet_buffer.getvalue()) / 1024
    rows = len(df)
    
    print(f"[OK] Backup {layer_name}:")
    print(f"   Path: s3://{bucket}/{object_name}")
    print(f"   Rows: {rows:,}")
    print(f"   Size: {size_kb:.2f} KB")
    
    return f"s3://{bucket}/{object_name}"


def backup_bronze(**context):
    """Backup camada Bronze (raw)"""
    return backup_layer(
        'bronze',
        '/opt/airflow/data/batch/bronze_daily.csv',
        'santander-bronze',
        **context
    )


def backup_silver(**context):
    """Backup camada Silver (clean)"""
    return backup_layer(
        'silver',
        '/opt/airflow/data/batch/silver_daily.csv',
        'santander-silver',
        **context
    )


def backup_gold(**context):
    """Backup camada Gold (aggregated)"""
    return backup_layer(
        'gold',
        '/opt/airflow/data/batch/gold_daily.csv',
        'santander-gold',
        **context
    )


def cleanup_old_backups(**context):
    """
    Remove backups com mais de 90 dias
    """
    minio_client = Minio(
        'minio:9000',
        access_key='minioadmin',
        secret_key='minioadmin',
        secure=False
    )
    
    cutoff_date = datetime.now() - timedelta(days=90)
    deleted_count = 0
    
    for bucket in ['santander-bronze', 'santander-silver', 'santander-gold']:
        if not minio_client.bucket_exists(bucket):
            continue
            
        objects = minio_client.list_objects(bucket, recursive=True)
        
        for obj in objects:
            # Extrair data do path: layer/dt=2026-02-13/data.parquet
            if '/dt=' in obj.object_name:
                date_str = obj.object_name.split('/dt=')[1].split('/')[0]
                try:
                    obj_date = datetime.strptime(date_str, '%Y-%m-%d')
                    if obj_date < cutoff_date:
                        minio_client.remove_object(bucket, obj.object_name)
                        deleted_count += 1
                        print(f"   Deleted: s3://{bucket}/{obj.object_name}")
                except ValueError:
                    pass
    
    print(f"[OK] Cleanup complete: {deleted_count} old backups removed")
    return deleted_count


def backup_report(**context):
    """
    Gera relatório de backup
    """
    ti = context['ti']
    
    bronze_path = ti.xcom_pull(task_ids='backup_bronze')
    silver_path = ti.xcom_pull(task_ids='backup_silver')
    gold_path = ti.xcom_pull(task_ids='backup_gold')
    deleted_count = ti.xcom_pull(task_ids='cleanup')
    
    report = {
        'date': context['ds'],
        'bronze': bronze_path,
        'silver': silver_path,
        'gold': gold_path,
        'deleted_old_backups': deleted_count,
        'status': 'SUCCESS'
    }
    
    print("\n" + "=" * 50)
    print("  BACKUP REPORT")
    print("=" * 50)
    print(f"Date:   {report['date']}")
    print(f"Bronze: {bronze_path}")
    print(f"Silver: {silver_path}")
    print(f"Gold:   {gold_path}")
    print(f"Cleaned: {deleted_count} old backups")
    print("=" * 50)
    
    return report


# Definir tasks
task_backup_bronze = PythonOperator(
    task_id='backup_bronze',
    python_callable=backup_bronze,
    dag=dag,
)

task_backup_silver = PythonOperator(
    task_id='backup_silver',
    python_callable=backup_silver,
    dag=dag,
)

task_backup_gold = PythonOperator(
    task_id='backup_gold',
    python_callable=backup_gold,
    dag=dag,
)

task_cleanup = PythonOperator(
    task_id='cleanup',
    python_callable=cleanup_old_backups,
    dag=dag,
)

task_report = PythonOperator(
    task_id='report',
    python_callable=backup_report,
    dag=dag,
)

# Pipeline: backups paralelos -> cleanup -> report
[task_backup_bronze, task_backup_silver, task_backup_gold] >> task_cleanup >> task_report
