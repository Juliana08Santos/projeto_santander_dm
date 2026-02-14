"""
Centralized Configuration Management
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file
env_path = Path(__file__).parent.parent.parent / '.env'
load_dotenv(dotenv_path=env_path)


class KafkaConfig:
    """Kafka connection settings"""
    BOOTSTRAP_SERVERS = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092')
    TOPIC = os.getenv('KAFKA_TOPIC', 'stock-prices')
    CONSUMER_TIMEOUT_MS = int(os.getenv('KAFKA_CONSUMER_TIMEOUT_MS', '10000'))
    AUTO_OFFSET_RESET = os.getenv('KAFKA_AUTO_OFFSET_RESET', 'earliest')


class MinIOConfig:
    """MinIO S3-compatible storage settings"""
    ENDPOINT = os.getenv('MINIO_ENDPOINT', 'localhost:9000')
    ACCESS_KEY = os.getenv('MINIO_ACCESS_KEY', 'minioadmin')
    SECRET_KEY = os.getenv('MINIO_SECRET_KEY', 'minioadmin')
    SECURE = os.getenv('MINIO_SECURE', 'false').lower() == 'true'
    
    # Buckets
    BUCKET_BRONZE = os.getenv('BUCKET_BRONZE', 'santander-bronze')
    BUCKET_SILVER = os.getenv('BUCKET_SILVER', 'santander-silver')
    BUCKET_GOLD = os.getenv('BUCKET_GOLD', 'santander-gold')
    
    @classmethod
    def get_buckets(cls):
        """Return all bucket names"""
        return {
            'bronze': cls.BUCKET_BRONZE,
            'silver': cls.BUCKET_SILVER,
            'gold': cls.BUCKET_GOLD
        }


class ObservabilityConfig:
    """Observability and monitoring settings"""
    ENABLED = os.getenv('OBSERVABILITY_ENABLED', 'true').lower() == 'true'
    PROMETHEUS_PORT = int(os.getenv('PROMETHEUS_PORT', '8000'))


class PipelineConfig:
    """Data pipeline settings"""
    EXECUTION_DATE_FORMAT = os.getenv('EXECUTION_DATE_FORMAT', '%Y-%m-%d')
    PARQUET_COMPRESSION = os.getenv('PARQUET_COMPRESSION', 'snappy')
