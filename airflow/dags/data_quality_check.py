"""
DAG Airflow - Data Quality Check

Executa verificações de qualidade nos dados:
- Completeness (dados faltantes)
- Validity (preços negativos, volumes impossíveis)
- Consistency (tickers duplicados, timestamps)
- Timeliness (dados muito antigos)

Schedule: 03:00 UTC diariamente
Alertas: Email se qualidade < 95%
"""

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.email import EmailOperator
from airflow.utils.dates import days_ago
from datetime import datetime, timedelta
import pandas as pd
import json

default_args = {
    'owner': 'data_quality_team',
    'depends_on_past': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=3),
    'email_on_failure': True,
    'email': ['quality@empresa.com'],
}

dag = DAG(
    'data_quality_check',
    default_args=default_args,
    description='Daily data quality monitoring',
    schedule_interval='0 3 * * *',  # 03:00 daily
    start_date=days_ago(1),
    catchup=False,
    tags=['quality', 'monitoring'],
)


def check_completeness(**context):
    """
    Verifica completude dos dados (campos obrigatórios)
    """
    df = pd.read_csv('/opt/airflow/data/batch/silver_daily.csv')
    
    # Campos obrigatórios
    required_fields = ['ticker', 'timestamp', 'volume']
    price_col = 'price' if 'price' in df.columns else 'preco_fechamento'
    required_fields.append(price_col)
    
    issues = []
    for field in required_fields:
        null_count = df[field].isnull().sum()
        if null_count > 0:
            issues.append(f"{field}: {null_count} nulls")
    
    completeness_score = (1 - len(issues) / len(required_fields)) * 100
    
    print(f"[OK] Completeness: {completeness_score:.2f}%")
    if issues:
        print("[AVISO]  Issues:", issues)
    
    return {'completeness': completeness_score, 'issues': issues}


def check_validity(**context):
    """
    Verifica validade dos dados (ranges, tipos)
    """
    df = pd.read_csv('/opt/airflow/data/batch/silver_daily.csv')
    
    price_col = 'price' if 'price' in df.columns else 'preco_fechamento'
    
    issues = []
    
    # Preços negativos
    negative_prices = (df[price_col] < 0).sum()
    if negative_prices > 0:
        issues.append(f"Negative prices: {negative_prices}")
    
    # Preços absurdos (> 100000)
    absurd_prices = (df[price_col] > 100000).sum()
    if absurd_prices > 0:
        issues.append(f"Absurd prices: {absurd_prices}")
    
    # Volumes negativos
    negative_volumes = (df['volume'] < 0).sum()
    if negative_volumes > 0:
        issues.append(f"Negative volumes: {negative_volumes}")
    
    total_checks = 3
    validity_score = (1 - min(len(issues), total_checks) / total_checks) * 100
    
    print(f"[OK] Validity: {validity_score:.2f}%")
    if issues:
        print("[AVISO]  Issues:", issues)
    
    return {'validity': validity_score, 'issues': issues}


def check_consistency(**context):
    """
    Verifica consistência (duplicatas, ordem temporal)
    """
    df = pd.read_csv('/opt/airflow/data/batch/silver_daily.csv')
    
    issues = []
    
    # Duplicatas
    duplicates = df.duplicated().sum()
    if duplicates > 0:
        issues.append(f"Duplicates: {duplicates}")
    
    # Tickers inválidos (não terminam com .SA)
    if 'ticker' in df.columns:
        invalid_tickers = (~df['ticker'].str.endswith('.SA', na=False)).sum()
        if invalid_tickers > 0:
            issues.append(f"Invalid tickers: {invalid_tickers}")
    
    # Timestamps fora de ordem
    df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
    out_of_order = (df['timestamp'].diff() < timedelta(0)).sum()
    if out_of_order > 0:
        issues.append(f"Out of order timestamps: {out_of_order}")
    
    total_checks = 3
    consistency_score = (1 - min(len(issues), total_checks) / total_checks) * 100
    
    print(f"[OK] Consistency: {consistency_score:.2f}%")
    if issues:
        print("[AVISO]  Issues:", issues)
    
    return {'consistency': consistency_score, 'issues': issues}


def check_timeliness(**context):
    """
    Verifica atualidade dos dados (lag de ingestão)
    """
    df = pd.read_csv('/opt/airflow/data/batch/silver_daily.csv')
    
    df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
    
    # Último timestamp do dataset
    latest_timestamp = df['timestamp'].max()
    now = datetime.now()
    
    # Lag em horas
    lag_hours = (now - latest_timestamp).total_seconds() / 3600
    
    # Score: 100% se lag < 1h, penaliza linearmente até 24h
    timeliness_score = max(0, 100 - (lag_hours - 1) * 4)
    
    print(f"[OK] Timeliness: {timeliness_score:.2f}%")
    print(f"   Lag: {lag_hours:.1f} hours")
    
    return {'timeliness': timeliness_score, 'lag_hours': lag_hours}


def calculate_overall_quality(**context):
    """
    Calcula score geral de qualidade
    """
    ti = context['ti']
    
    completeness = ti.xcom_pull(task_ids='completeness')['completeness']
    validity = ti.xcom_pull(task_ids='validity')['validity']
    consistency = ti.xcom_pull(task_ids='consistency')['consistency']
    timeliness = ti.xcom_pull(task_ids='timeliness')['timeliness']
    
    # Score ponderado
    overall_score = (
        completeness * 0.3 +
        validity * 0.3 +
        consistency * 0.2 +
        timeliness * 0.2
    )
    
    print("\n" + "=" * 50)
    print("  QUALITY REPORT")
    print("=" * 50)
    print(f"Completeness: {completeness:.2f}%")
    print(f"Validity:     {validity:.2f}%")
    print(f"Consistency:  {consistency:.2f}%")
    print(f"Timeliness:   {timeliness:.2f}%")
    print(f"\nOVERALL:      {overall_score:.2f}%")
    print("=" * 50)
    
    # Salvar report
    report = {
        'date': context['ds'],
        'completeness': completeness,
        'validity': validity,
        'consistency': consistency,
        'timeliness': timeliness,
        'overall': overall_score
    }
    
    report_path = f"/opt/airflow/data/quality/reports/quality_report_{context['ds']}.json"
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2)
    
    # Trigger alerta se < 95%
    if overall_score < 95:
        raise Exception(f"[AVISO]  QUALITY ALERT: Score {overall_score:.2f}% < 95%")
    
    return report


# Definir tasks
task_completeness = PythonOperator(
    task_id='completeness',
    python_callable=check_completeness,
    dag=dag,
)

task_validity = PythonOperator(
    task_id='validity',
    python_callable=check_validity,
    dag=dag,
)

task_consistency = PythonOperator(
    task_id='consistency',
    python_callable=check_consistency,
    dag=dag,
)

task_timeliness = PythonOperator(
    task_id='timeliness',
    python_callable=check_timeliness,
    dag=dag,
)

task_overall = PythonOperator(
    task_id='overall_quality',
    python_callable=calculate_overall_quality,
    dag=dag,
)

# Pipeline paralelo
[task_completeness, task_validity, task_consistency, task_timeliness] >> task_overall
