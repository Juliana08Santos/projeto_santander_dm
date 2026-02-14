"""
Streaming Ingestion Module
Kafka producers and consumers for real-time data ingestion
"""

from .kafka_producer import StockDataProducer
from .kafka_consumer import StockDataConsumer

__all__ = ['StockDataProducer', 'StockDataConsumer']
