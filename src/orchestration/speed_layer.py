"""
Lambda Architecture - Speed Layer
Processamento streaming em tempo real com baixa latência

Características:
- Consome Kafka em tempo real
- Baixa latência, menor precisão
- Output: Redis cache para queries rápidas
- Mantém dados apenas recentes (últimas 24h)
"""

import logging
import json
from datetime import datetime, timedelta
from typing import Dict, Optional, List
import redis
from kafka import KafkaConsumer
from dataclasses import dataclass, asdict
import pandas as pd

from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class SpeedMetric:
    """Métrica computada no speed layer"""
    ticker: str
    metric_name: str
    value: float
    timestamp: datetime
    ttl_seconds: int = 86400  # 24 horas
    
    def to_dict(self) -> Dict:
        """Converter para dicionário"""
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'SpeedMetric':
        """Criar a partir de dicionário"""
        data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        return cls(**data)


class SpeedLayer:
    """
    Speed Layer da Arquitetura Lambda
    Processamento streaming em tempo real
    """
    
    def __init__(
        self, 
        kafka_config: Optional[Dict] = None,
        redis_config: Optional[Dict] = None
    ):
        """
        Inicializar Speed Layer
        
        Args:
            kafka_config: Configuração do Kafka
            redis_config: Configuração do Redis
        """
        self.kafka_config = kafka_config or {
            'bootstrap_servers': ['localhost:9092'],
            'group_id': 'speed_layer_consumer',
            'auto_offset_reset': 'latest',
            'enable_auto_commit': True,
            'value_deserializer': lambda m: json.loads(m.decode('utf-8'))
        }
        
        self.redis_config = redis_config or {
            'host': 'localhost',
            'port': 6379,
            'db': 0,
            'decode_responses': True
        }
        
        self.redis_client = None
        self.consumer = None
        
        # Métricas em memória (buffer)
        self.metrics_buffer: Dict[str, List[float]] = {}
        self.buffer_size = 100  # Últimos 100 pontos
    
    def _get_redis(self) -> redis.Redis:
        """Obter cliente Redis"""
        if not self.redis_client:
            self.redis_client = redis.Redis(**self.redis_config)
        return self.redis_client
    
    def _get_consumer(self, topics: List[str]) -> KafkaConsumer:
        """Criar consumer Kafka"""
        if not self.consumer:
            self.consumer = KafkaConsumer(*topics, **self.kafka_config)
        return self.consumer
    
    def start_streaming(self, topics: List[str] = None) -> None:
        """
        Iniciar processamento streaming
        
        Args:
            topics: Lista de tópicos Kafka para consumir
        """
        topics = topics or ['stocks']
        
        logger.info(f"Starting Speed Layer streaming", extra={'topics': topics})
        
        consumer = self._get_consumer(topics)
        redis_client = self._get_redis()
        
        try:
            for message in consumer:
                try:
                    # Parse message
                    data = message.value
                    
                    # Process in real-time
                    metrics = self._process_realtime(data)
                    
                    # Save to Redis
                    self._save_to_redis(metrics, redis_client)
                    
                    # Update buffer for window aggregations
                    self._update_buffer(data)
                    
                except Exception as e:
                    logger.error(f"Failed to process message: {e}")
                    continue
                    
        except KeyboardInterrupt:
            logger.info("Speed Layer stopped by user")
        finally:
            consumer.close()
    
    def _process_realtime(self, data: Dict) -> List[SpeedMetric]:
        """
        Processar dados em tempo real e computar métricas
        
        Args:
            data: Dados do Kafka
        
        Returns:
            Lista de métricas computadas
        """
        ticker = data.get('ticker')
        timestamp = datetime.fromisoformat(data.get('timestamp', datetime.now().isoformat()))
        
        metrics = []
        
        # Métrica 1: Preço atual
        if 'close' in data:
            metrics.append(SpeedMetric(
                ticker=ticker,
                metric_name='current_price',
                value=float(data['close']),
                timestamp=timestamp
            ))
        
        # Métrica 2: Volume atual
        if 'volume' in data:
            metrics.append(SpeedMetric(
                ticker=ticker,
                metric_name='current_volume',
                value=float(data['volume']),
                timestamp=timestamp
            ))
        
        # Métrica 3: Variação percentual
        if 'open' in data and 'close' in data:
            pct_change = ((float(data['close']) - float(data['open'])) / float(data['open'])) * 100
            metrics.append(SpeedMetric(
                ticker=ticker,
                metric_name='daily_pct_change',
                value=pct_change,
                timestamp=timestamp
            ))
        
        # Métrica 4: Spread (High - Low)
        if 'high' in data and 'low' in data:
            spread = float(data['high']) - float(data['low'])
            metrics.append(SpeedMetric(
                ticker=ticker,
                metric_name='price_spread',
                value=spread,
                timestamp=timestamp
            ))
        
        return metrics
    
    def _save_to_redis(self, metrics: List[SpeedMetric], redis_client: redis.Redis) -> None:
        """
        Salvar métricas no Redis com TTL
        
        Args:
            metrics: Lista de métricas
            redis_client: Cliente Redis
        """
        for metric in metrics:
            # Key pattern: speed:{ticker}:{metric_name}
            key = f"speed:{metric.ticker}:{metric.metric_name}"
            
            # Save as JSON
            redis_client.setex(
                key,
                metric.ttl_seconds,
                json.dumps(metric.to_dict())
            )
            
            # Also save to time-series (sorted set)
            ts_key = f"speed_ts:{metric.ticker}:{metric.metric_name}"
            score = metric.timestamp.timestamp()
            redis_client.zadd(ts_key, {json.dumps(metric.to_dict()): score})
            
            # Cleanup old entries (keep last 24h)
            cutoff = (datetime.now() - timedelta(hours=24)).timestamp()
            redis_client.zremrangebyscore(ts_key, 0, cutoff)
    
    def _update_buffer(self, data: Dict) -> None:
        """
        Atualizar buffer de métricas para agregações de janela
        
        Args:
            data: Dados do Kafka
        """
        ticker = data.get('ticker')
        
        if ticker not in self.metrics_buffer:
            self.metrics_buffer[ticker] = []
        
        # Add to buffer
        if 'close' in data:
            self.metrics_buffer[ticker].append(float(data['close']))
        
        # Keep only last N points
        if len(self.metrics_buffer[ticker]) > self.buffer_size:
            self.metrics_buffer[ticker] = self.metrics_buffer[ticker][-self.buffer_size:]
    
    def compute_window_aggregations(self, ticker: str) -> Dict:
        """
        Computar agregações de janela deslizante
        
        Args:
            ticker: Código do ativo
        
        Returns:
            Dicionário com agregações
        """
        if ticker not in self.metrics_buffer:
            return {}
        
        values = self.metrics_buffer[ticker]
        
        if not values:
            return {}
        
        # Compute statistics
        df = pd.Series(values)
        
        aggregations = {
            'ticker': ticker,
            'window_size': len(values),
            'current_price': values[-1] if values else None,
            'min_price': df.min(),
            'max_price': df.max(),
            'avg_price': df.mean(),
            'std_price': df.std(),
            'volatility': (df.std() / df.mean()) * 100 if df.mean() != 0 else 0,
            'timestamp': datetime.now().isoformat()
        }
        
        # Save to Redis
        redis_client = self._get_redis()
        key = f"speed_window:{ticker}"
        redis_client.setex(key, 3600, json.dumps(aggregations))
        
        return aggregations
    
    def get_current_metrics(
        self, 
        ticker: str, 
        metric_names: Optional[List[str]] = None
    ) -> Dict:
        """
        Obter métricas atuais do Redis
        
        Args:
            ticker: Código do ativo
            metric_names: Lista de métricas (None = todas)
        
        Returns:
            Dicionário com métricas
        """
        redis_client = self._get_redis()
        
        if metric_names is None:
            metric_names = ['current_price', 'current_volume', 'daily_pct_change', 'price_spread']
        
        metrics = {}
        for metric_name in metric_names:
            key = f"speed:{ticker}:{metric_name}"
            data = redis_client.get(key)
            
            if data:
                metric = SpeedMetric.from_dict(json.loads(data))
                metrics[metric_name] = metric.value
        
        # Add window aggregations
        window_key = f"speed_window:{ticker}"
        window_data = redis_client.get(window_key)
        if window_data:
            metrics['window_aggregations'] = json.loads(window_data)
        
        return metrics
    
    def get_time_series(
        self, 
        ticker: str, 
        metric_name: str,
        minutes: int = 60
    ) -> List[Dict]:
        """
        Obter série temporal do Redis
        
        Args:
            ticker: Código do ativo
            metric_name: Nome da métrica
            minutes: Últimos N minutos
        
        Returns:
            Lista de pontos da série temporal
        """
        redis_client = self._get_redis()
        
        ts_key = f"speed_ts:{ticker}:{metric_name}"
        
        # Get last N minutes
        cutoff = (datetime.now() - timedelta(minutes=minutes)).timestamp()
        results = redis_client.zrangebyscore(ts_key, cutoff, '+inf')
        
        time_series = [json.loads(r) for r in results]
        
        return time_series
    
    def get_realtime_latency(self) -> Dict:
        """
        Obter latência do speed layer
        
        Returns:
            Métricas de latência
        """
        redis_client = self._get_redis()
        
        # Get random metric to check latency
        keys = redis_client.keys('speed:*:current_price')
        
        if not keys:
            return {'latency_ms': None, 'status': 'no_data'}
        
        # Check timestamp of last update
        key = keys[0]
        data = redis_client.get(key)
        
        if data:
            metric = SpeedMetric.from_dict(json.loads(data))
            latency = (datetime.now() - metric.timestamp).total_seconds() * 1000
            
            return {
                'latency_ms': latency,
                'status': 'ok' if latency < 500 else 'slow',
                'last_update': metric.timestamp.isoformat()
            }
        
        return {'latency_ms': None, 'status': 'unknown'}


# CLI Interface
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Speed Layer Streaming')
    parser.add_argument('--topics', nargs='+', default=['stocks'], help='Kafka topics')
    parser.add_argument('--ticker', type=str, help='Get metrics for ticker')
    parser.add_argument('--window', action='store_true', help='Compute window aggregations')
    
    args = parser.parse_args()
    
    speed_layer = SpeedLayer()
    
    if args.ticker:
        if args.window:
            agg = speed_layer.compute_window_aggregations(args.ticker)
            print(f"Window aggregations for {args.ticker}:")
            print(json.dumps(agg, indent=2))
        else:
            metrics = speed_layer.get_current_metrics(args.ticker)
            print(f"Current metrics for {args.ticker}:")
            print(json.dumps(metrics, indent=2))
    else:
        # Start streaming
        print(f"Starting Speed Layer for topics: {args.topics}")
        speed_layer.start_streaming(args.topics)
