"""
Observability Exporter - Prometheus Metrics

Exporta métricas do pipeline para Prometheus/Grafana:
- Status Kafka (mensagens, lag, throughput)
- Pipeline Quality (taxa sucesso, erros, latência)
- Business Metrics (preços, volatilidade, volume)
"""

from prometheus_client import start_http_server, Gauge, Counter, Histogram, Summary
import time
import logging
from typing import Dict, Any
from kafka import KafkaConsumer, KafkaAdminClient
from kafka.structs import TopicPartition
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================
# MÉTRICAS PROMETHEUS
# ============================================

# KAFKA METRICS
kafka_messages_total = Counter('kafka_messages_consumed_total', 'Total Kafka messages consumed', ['topic'])
kafka_consumer_lag = Gauge('kafka_consumer_lag', 'Consumer lag', ['topic', 'partition'])
kafka_throughput_bytes = Counter('kafka_throughput_bytes_total', 'Kafka throughput in bytes', ['direction'])

# PIPELINE QUALITY METRICS
pipeline_records_processed = Counter('pipeline_records_processed_total', 'Records processed', ['layer'])
pipeline_errors = Counter('pipeline_errors_total', 'Pipeline errors', ['error_type'])
pipeline_processing_duration = Histogram('pipeline_processing_duration_seconds', 'Processing duration', ['layer'])
data_quality_valid_records = Gauge('data_quality_valid_records', 'Valid records count')
data_quality_invalid_records = Gauge('data_quality_invalid_records', 'Invalid records count')
data_quality_null_values = Gauge('data_quality_null_values', 'Null values detected')
data_quality_duplicates = Counter('data_quality_duplicates_total', 'Duplicate records removed')

# BUSINESS METRICS
stock_price = Gauge('stock_price', 'Current stock price', ['ticker'])
stock_volume = Gauge('stock_volume', 'Trading volume', ['ticker'])
stock_volatility = Gauge('stock_volatility_coefficient', 'Volatility coefficient', ['ticker'])


class ObservabilityExporter:
    """
    Exportador de métricas para Prometheus
    
    Uso:
        exporter = ObservabilityExporter(port=8000)
        exporter.start()
        exporter.record_kafka_message('stock-prices')
        exporter.record_processing_time('bronze', 0.5)
    """
    
    def __init__(self, port: int = 8000):
        self.port = port
        self.running = False
        
    def start(self):
        """Inicia servidor HTTP de métricas"""
        start_http_server(self.port)
        self.running = True
        logger.info(f"Prometheus exporter rodando em http://localhost:{self.port}/metrics")
        
    def record_kafka_message(self, topic: str, bytes_size: int = 0):
        """Registra mensagem Kafka consumida"""
        kafka_messages_total.labels(topic=topic).inc()
        if bytes_size > 0:
            kafka_throughput_bytes.labels(direction='in').inc(bytes_size)
            
    def record_consumer_lag(self, topic: str, partition: int, lag: int):
        """Registra lag do consumer"""
        kafka_consumer_lag.labels(topic=topic, partition=partition).set(lag)
        
    def record_pipeline_processing(self, layer: str, count: int, duration: float):
        """Registra processamento do pipeline"""
        pipeline_records_processed.labels(layer=layer).inc(count)
        pipeline_processing_duration.labels(layer=layer).observe(duration)
        
    def record_pipeline_error(self, error_type: str):
        """Registra erro no pipeline"""
        pipeline_errors.labels(error_type=error_type).inc()
        
    def record_data_quality(self, valid: int, invalid: int, nulls: int, duplicates: int = 0):
        """Registra métricas de qualidade"""
        data_quality_valid_records.set(valid)
        data_quality_invalid_records.set(invalid)
        data_quality_null_values.set(nulls)
        if duplicates > 0:
            data_quality_duplicates.inc(duplicates)
            
    def record_stock_metrics(self, ticker: str, price: float, volume: int, volatility: float):
        """Registra métricas de negócio (ações)"""
        stock_price.labels(ticker=ticker).set(price)
        stock_volume.labels(ticker=ticker).set(volume)
        stock_volatility.labels(ticker=ticker).set(volatility)
        

class KafkaLagMonitor:
    """
    Monitor de lag do Kafka Consumer
    """
    
    def __init__(self, bootstrap_servers: str, group_id: str, topic: str):
        self.bootstrap_servers = bootstrap_servers
        self.group_id = group_id
        self.topic = topic
        self.admin_client = KafkaAdminClient(
            bootstrap_servers=bootstrap_servers,
            client_id='lag_monitor'
        )
        
    def get_consumer_lag(self) -> Dict[int, int]:
        """
        Calcula lag por partição
        
        Returns:
            Dict[partition_id, lag]
        """
        consumer = KafkaConsumer(
            self.topic,
            bootstrap_servers=self.bootstrap_servers,
            group_id=self.group_id,
            enable_auto_commit=False
        )
        
        lag_by_partition = {}
        
        for partition in consumer.partitions_for_topic(self.topic):
            tp = TopicPartition(self.topic, partition)
            
            # Offset atual do consumer
            committed = consumer.committed(tp)
            if committed is None:
                committed = 0
                
            # Último offset disponível
            consumer.seek_to_end(tp)
            last_offset = consumer.position(tp)
            
            # Lag = diferença
            lag = last_offset - committed
            lag_by_partition[partition] = lag
            
        consumer.close()
        return lag_by_partition


def main():
    """
    Exemplo de uso standalone
    """
    exporter = ObservabilityExporter(port=8000)
    exporter.start()
    
    logger.info("Exportando métricas exemplo...")
    
    # Simular métricas
    while True:
        try:
            # Kafka
            exporter.record_kafka_message('stock-prices', bytes_size=1024)
            exporter.record_consumer_lag('stock-prices', 0, 10)
            
            # Pipeline
            exporter.record_pipeline_processing('bronze', 100, 0.5)
            exporter.record_pipeline_processing('silver', 98, 0.3)
            exporter.record_pipeline_processing('gold', 98, 0.2)
            
            # Qualidade
            exporter.record_data_quality(valid=98, invalid=2, nulls=5, duplicates=1)
            
            # Business
            exporter.record_stock_metrics('PETR4.SA', 35.50, 1500000, 0.15)
            exporter.record_stock_metrics('VALE3.SA', 65.20, 2000000, 0.18)
            
            time.sleep(10)
            
        except KeyboardInterrupt:
            logger.info("Parando exporter...")
            break


if __name__ == '__main__':
    main()
