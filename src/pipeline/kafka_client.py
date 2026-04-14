"""
Kafka Consumer Client - Production-grade with resilience patterns

Features:
- Exponential backoff retry for connection failures
- Circuit breaker to prevent cascade failures
- Structured logging with correlation IDs
- Health check monitoring
- Graceful shutdown handling
"""
import json
import time
from typing import List, Dict, Optional, Callable, Any, Union
from kafka import KafkaConsumer
from kafka.errors import NoBrokersAvailable, KafkaError, KafkaTimeoutError as KafkaTimeoutErr

from src.config.settings import KafkaConfig
from src.utils import get_logger, retry_with_backoff, CircuitBreaker, timeout
from src.pipeline.exceptions import (
    KafkaConnectionError,
    TimeoutError as PipelineTimeoutError
)

# Inicializar structured logger
logger = get_logger(__name__)

# Circuit breaker for Kafka connections (opens after 5 failures in 120s)
kafka_circuit_breaker = CircuitBreaker(
    failure_threshold=5,
    recovery_timeout=60.0,
    time_window=120.0
)


class KafkaClient:
    """
    Production-grade Kafka consumer with resilience patterns.
    
    Design decisions:
    - Uses circuit breaker to fail fast when Kafka is down
    - Implements exponential backoff for transient failures
    - Structured logging for observability in production
    - Supports batch consumption for performance
    
    Example:
        # Context manager (recomendado - garante cleanup)
        with KafkaClient() as kafka:
            result = kafka.consume_messages(max_messages=10000)
        
        # Manual (necessita close explícito)
        client = KafkaClient()
        try:
            client.connect()
            result = client.consume_messages(max_messages=10000)
        finally:
            client.close()
    """
    
    def __init__(self, config: Optional[KafkaConfig] = None):
        self.config = config or KafkaConfig()
        self.consumer = None
        self._is_connected = False
        
        logger.info(
            "Initializing KafkaClient",
            extra={'extra_data': {
                'bootstrap_servers': self.config.BOOTSTRAP_SERVERS,
                'topic': self.config.TOPIC
            }}
        )
    
    def __enter__(self):
        """Context manager entry - conecta automaticamente."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - garante cleanup de recursos."""
        self.close()
        return False  # Propaga exceções
        
    @retry_with_backoff(
        max_attempts=5,
        initial_delay=2.0,
        exponential_base=2.0,
        exceptions=(NoBrokersAvailable, KafkaError, ConnectionError)
    )
    @kafka_circuit_breaker
    @timeout(30.0)  # Prevent hanging on dead brokers
    def connect(self) -> KafkaConsumer:
        """
        Connect to Kafka broker with retry and circuit breaker.
        
        Retry pattern: 2s, 4s, 8s, 16s, 32s waits between attempts.
        Circuit breaker opens after 5 failures to prevent wasting time.
        
        Retorna:
            KafkaConsumer instance
            
        Lanca:
            ConnectionError: When Kafka is not reachable after retries
            TimeoutError: If connection attempt exceeds 30s
        """
        logger.info(
            "Connecting to Kafka broker",
            extra={'extra_data': {'server': self.config.BOOTSTRAP_SERVERS}}
        )
        
        try:
            self.consumer = KafkaConsumer(
                self.config.TOPIC,
                bootstrap_servers=self.config.BOOTSTRAP_SERVERS,
                auto_offset_reset=self.config.AUTO_OFFSET_RESET,
                enable_auto_commit=False,
                consumer_timeout_ms=self.config.CONSUMER_TIMEOUT_MS,
                value_deserializer=lambda x: json.loads(x.decode('utf-8')),
                # Performance optimizations for high-throughput
                max_poll_records=500,  # Batch size per poll
                fetch_min_bytes=1024,  # Wait for at least 1KB
                fetch_max_wait_ms=500  # Or max 500ms
            )
            
            self._is_connected = True
            
            logger.info(
                "Successfully connected to Kafka",
                extra={'extra_data': {
                    'topic': self.config.TOPIC,
                    'partitions': len(self.consumer.partitions_for_topic(self.config.TOPIC) or [])
                }}
            )
            
            return self.consumer
            
        except NoBrokersAvailable as e:
            logger.error(
                "No Kafka brokers available",
                extra={'extra_data': {'server': self.config.BOOTSTRAP_SERVERS}},
                exc_info=True
            )
            raise KafkaConnectionError(
                broker=self.config.BOOTSTRAP_SERVERS,
                original_error=e
            ) from e
        
        except KafkaTimeoutErr as e:
            logger.error("Kafka connection timeout", exc_info=True)
            raise PipelineTimeoutError(
                operation=f"Kafka connection to {self.config.BOOTSTRAP_SERVERS}",
                timeout_seconds=30.0
            ) from e
    
    def consume_messages(
        self,
        callback: Optional[Callable[[Dict[str, Any]], None]] = None,
        max_messages: Optional[int] = None,
        batch_size: int = 1000
    ) -> Dict[str, Union[List[Dict[str, Any]], int, float]]:
        """
        Consume messages from Kafka with batching and progress tracking.
        
        Performance optimization:
        - Processes in batches to reduce memory pressure
        - Optional max_messages limit for bounded consumption
        - Progress logging every batch_size records
        
        Argumentos:
            callback: Function to call for each message (e.g., metrics recording)
            max_messages: Maximum messages to consume (None = all available)
            batch_size: Progress log frequency
            
        Retorna:
            Dict with keys: messages, count, duration, bytes_consumed
            
        Lanca:
            RuntimeError: If consumer not connected
            ValueError: If invalid parameters
            KafkaError: On consumption errors
        """
        # Validar conexão
        if not self.consumer or not self._is_connected:
            raise RuntimeError(
                "Consumer não conectado. Execute connect() primeiro."
            )
        
        # Validar parâmetros
        if max_messages is not None and max_messages <= 0:
            raise ValueError(
                f"max_messages deve ser > 0, recebido: {max_messages}"
            )
        
        if batch_size <= 0:
            raise ValueError(
                f"batch_size deve ser > 0, recebido: {batch_size}"
            )
        
        if callback is not None and not callable(callback):
            raise TypeError(
                f"callback deve ser callable, recebido: {type(callback).__name__}"
            )
        
        logger.info(
            "Starting message consumption",
            extra={'extra_data': {
                'max_messages': max_messages or 'unlimited',
                'batch_size': batch_size
            }}
        )
        
        messages = []
        count = 0
        bytes_consumed = 0
        start_time = time.time()
        
        try:
            for message in self.consumer:
                messages.append(message.value)
                count += 1
                bytes_consumed += len(str(message.value).encode('utf-8'))
                
                # Call metrics callback if provided
                if callback:
                    callback(message)
                
                # Progress logging (every batch_size records)
                if count % batch_size == 0:
                    elapsed = time.time() - start_time
                    throughput = count / elapsed if elapsed > 0 else 0
                    
                    logger.debug(
                        f"Consumption progress: {count:,} messages",
                        extra={'extra_data': {
                            'throughput_msg_per_sec': round(throughput, 2),
                            'elapsed_seconds': round(elapsed, 2)
                        }}
                    )
                
                # Parar if max_messages reached
                if max_messages and count >= max_messages:
                    logger.info(f"Reached max_messages limit: {max_messages:,}")
                    break
        
        except KafkaError as e:
            logger.error(
                "Kafka consumption error",
                extra={'extra_data': {'messages_consumed': count}},
                exc_info=True
            )
            raise
        
        duration = time.time() - start_time
        throughput = count / duration if duration > 0 else 0
        
        logger.info(
            "Message consumption completed",
            extra={'extra_data': {
                'total_messages': count,
                'duration_seconds': round(duration, 2),
                'throughput_msg_per_sec': round(throughput, 2),
                'bytes_consumed': bytes_consumed
            }}
        )
        
        return {
            'messages': messages,
            'count': count,
            'duration': duration,
            'throughput': throughput,
            'bytes_consumed': bytes_consumed
        }
    
    def health_check(self) -> bool:
        """
        Check if Kafka connection is healthy.
        
        Useful for readiness probes in Kubernetes deployments.
        
        Retorna:
            True if connected and can list topics, False otherwise
        """
        try:
            if not self.consumer or not self._is_connected:
                return False
            
            # Try to list topics (lightweight operation)
            topics = self.consumer.topics()
            return len(topics) > 0
            
        except Exception as e:
            logger.warning(f"Health check failed: {e}")
            return False
    
    def close(self):
        """
        Gracefully close consumer connection.
        
        Commits offsets and releases resources properly.
        Important for avoiding message reprocessing on restart.
        
        Safe to call multiple times (idempotent).
        """
        if self.consumer:
            try:
                logger.info(
                    "Closing Kafka consumer",
                    extra={'extra_data': {'correlation_id': getattr(self, 'correlation_id', None)}}
                )
                # Commit offsets antes de fechar (evita reprocessamento)
                try:
                    self.consumer.commit()
                    logger.debug("Offsets committed successfully")
                except Exception as commit_error:
                    logger.warning(f"Failed to commit offsets: {commit_error}")
                
                self.consumer.close(autocommit=False)
                self._is_connected = False
                logger.info("Kafka consumer closed successfully")
            except Exception as e:
                logger.error(
                    "Error closing Kafka consumer",
                    extra={'extra_data': {'error': str(e)}},
                    exc_info=True
                )
            finally:
                self.consumer = None
                self._is_connected = False
