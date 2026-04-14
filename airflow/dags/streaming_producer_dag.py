"""
Airflow DAG - Streaming Producer Automático
Producer contínuo consumindo APIs externas

Schedule: A cada 5 minutos
Retries: 3
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago
import json
from kafka import KafkaProducer
import yfinance as yf
import requests

# Default args
default_args = {
    'owner': 'data_engineering',
    'depends_on_past': False,
    'email_on_failure': False,
    'retries': 3,
    'retry_delay': timedelta(minutes=1),
}

# DAG definition
dag = DAG(
    'streaming_producer_automatic',
    default_args=default_args,
    description='Producer automático consumindo Yahoo Finance e Banco Central',
    schedule_interval='*/5 * * * *',  # A cada 5 minutos
    start_date=days_ago(1),
    catchup=False,
    tags=['streaming', 'producer', 'apis', 'automatic'],
)


def produce_stock_data(**context):
    """
    Consumir Yahoo Finance e enviar para Kafka
    """
    producer = KafkaProducer(
        bootstrap_servers='kafka:9092',  # Nome do container Docker
        value_serializer=lambda v: json.dumps(v).encode('utf-8')
    )
    
    tickers = ['PETR4.SA', 'VALE3.SA', 'ITUB4.SA', 'BBDC4.SA', 'ABEV3.SA']
    
    total_sent = 0
    for ticker_symbol in tickers:
        try:
            ticker = yf.Ticker(ticker_symbol)
            hist = ticker.history(period='1d')
            
            if not hist.empty:
                message = {
                    'ticker': ticker_symbol.replace('.SA', ''),
                    'price': float(hist['Close'].iloc[-1]),
                    'volume': int(hist['Volume'].iloc[-1]),
                    'timestamp': datetime.now().isoformat(),
                    'source': 'yahoo_finance'
                }
                
                producer.send('stock-prices', message)
                total_sent += 1
                print(f"✅ {ticker_symbol}: R$ {message['price']:.2f}")
        
        except Exception as e:
            print(f"❌ Erro ao processar {ticker_symbol}: {e}")
    
    producer.flush()
    producer.close()
    
    print(f"\n📊 Total enviado: {total_sent} mensagens")
    
    # Push para XCom
    context['task_instance'].xcom_push(key='total_messages', value=total_sent)
    
    return {'status': 'success', 'total_messages': total_sent}


def produce_economic_indicators(**context):
    """
    Consumir Banco Central e enviar para Kafka
    """
    producer = KafkaProducer(
        bootstrap_servers='kafka:9092',
        value_serializer=lambda v: json.dumps(v).encode('utf-8')
    )
    
    indicators = {
        'selic': 432,      # Taxa SELIC
        'ipca': 433,       # IPCA
        'dolar': 1        # Dólar comercial
    }
    
    total_sent = 0
    for name, serie_id in indicators.items():
        try:
            url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie_id}/dados/ultimos/1?formato=json"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data:
                    message = {
                        'indicator': name,
                        'value': float(data[0]['valor']),
                        'date': data[0]['data'],
                        'timestamp': datetime.now().isoformat(),
                        'source': 'banco_central'
                    }
                    
                    producer.send('economic-indicators', message)
                    total_sent += 1
                    print(f"✅ {name.upper()}: {message['value']}")
        
        except Exception as e:
            print(f"❌ Erro ao processar {name}: {e}")
    
    producer.flush()
    producer.close()
    
    print(f"\n📊 Total enviado: {total_sent} indicadores")
    
    context['task_instance'].xcom_push(key='total_indicators', value=total_sent)
    
    return {'status': 'success', 'total_indicators': total_sent}


def validate_data_flow(**context):
    """
    Validar que dados estão chegando no PostgreSQL
    """
    import psycopg2
    
    try:
        conn = psycopg2.connect(
            host='postgres',
            port=5432,
            database='santander_stocks',
            user='admin',
            password='admin123'
        )
        
        cursor = conn.cursor()
        
        # Contar registros dos últimos 10 minutos
        cursor.execute("""
            SELECT COUNT(*) 
            FROM stock_prices 
            WHERE timestamp > NOW() - INTERVAL '10 minutes'
        """)
        
        count = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        print(f"✅ {count} registros nos últimos 10 minutos")
        
        context['task_instance'].xcom_push(key='recent_records', value=count)
        
        return {'status': 'success', 'recent_records': count}
    
    except Exception as e:
        print(f"❌ Erro na validação: {e}")
        return {'status': 'error', 'message': str(e)}


# Tasks
task_produce_stocks = PythonOperator(
    task_id='produce_stock_data',
    python_callable=produce_stock_data,
    dag=dag,
)

task_produce_indicators = PythonOperator(
    task_id='produce_economic_indicators',
    python_callable=produce_economic_indicators,
    dag=dag,
)

task_validate = PythonOperator(
    task_id='validate_data_flow',
    python_callable=validate_data_flow,
    dag=dag,
)

# Dependencies (produzir em paralelo, depois validar)
[task_produce_stocks, task_produce_indicators] >> task_validate
