"""
Unit Tests - Lambda Architecture Components
Testes para Batch Layer, Speed Layer, Serving Layer
"""

import pytest
import pandas as pd
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
import json

from src.orchestration.batch_layer import BatchLayer
from src.orchestration.speed_layer import SpeedLayer, SpeedMetric
from src.orchestration.serving_layer import ServingLayer, QueryResult


class TestBatchLayer:
    """Tests for Batch Layer"""
    
    @pytest.fixture
    def mock_db_connection(self):
        """Mock database connection"""
        with patch('psycopg2.connect') as mock_conn:
            mock_cursor = Mock()
            mock_conn.return_value.cursor.return_value = mock_cursor
            yield mock_conn
    
    @pytest.fixture
    def batch_layer(self, mock_db_connection):
        """Create BatchLayer instance with mocked DB"""
        return BatchLayer(
            db_config={
                'host': 'localhost',
                'database': 'stocks_test',
                'user': 'test',
                'password': 'test',
                'port': 5432
            }
        )
    
    def test_create_batch_views(self, batch_layer, mock_db_connection):
        """Test creating batch views"""
        batch_layer.create_batch_views()
        
        # Verify cursor executed SQL
        cursor = mock_db_connection.return_value.cursor.return_value
        assert cursor.execute.called
        assert cursor.execute.call_count >= 3  # At least 3 views
    
    def test_compute_aggregations(self, batch_layer):
        """Test computing aggregations"""
        # Sample data
        df = pd.DataFrame({
            'ticker': ['PETR4.SA'] * 5,
            'date': pd.date_range('2026-01-01', periods=5),
            'open': [30.0, 30.5, 31.0, 30.8, 31.2],
            'high': [31.0, 31.5, 32.0, 31.8, 32.2],
            'low': [29.5, 30.0, 30.5, 30.3, 30.7],
            'close': [30.5, 31.0, 31.5, 31.0, 31.5],
            'volume': [1000000, 1200000, 1100000, 1300000, 1250000],
            'daily_return': [0.0167, 0.0164, 0.0161, 0.0065, 0.0097]
        })
        
        agg = batch_layer._compute_aggregations(df, datetime(2026, 1, 1))
        
        # Verify aggregations
        assert 'ticker' in agg.columns
        assert 'date' in agg.columns
        assert 'open_first' in agg.columns
        assert 'close_last' in agg.columns
        assert 'high_max' in agg.columns
        assert 'low_min' in agg.columns
        assert 'volume_sum' in agg.columns
    
    def test_get_aggregates(self, batch_layer, mock_db_connection):
        """Test retrieving aggregates"""
        # Mock cursor fetchall
        cursor = mock_db_connection.return_value.cursor.return_value
        cursor.fetchall.return_value = [
            ('2026-01-01', 'PETR4.SA', 30.0, 32.0, 29.5, 31.5, 5000000)
        ]
        cursor.description = [
            ('date',), ('ticker',), ('open',), ('high',), ('low',), ('close',), ('volume',)
        ]
        
        result = batch_layer.get_aggregates(
            ticker='PETR4.SA',
            start_date=datetime(2026, 1, 1),
            end_date=datetime(2026, 1, 31)
        )
        
        assert isinstance(result, pd.DataFrame)
        assert not result.empty


class TestSpeedLayer:
    """Tests for Speed Layer"""
    
    @pytest.fixture
    def mock_redis(self):
        """Mock Redis client"""
        with patch('redis.Redis') as mock:
            mock_client = Mock()
            mock.return_value = mock_client
            yield mock_client
    
    @pytest.fixture
    def mock_kafka_consumer(self):
        """Mock Kafka consumer"""
        with patch('kafka.KafkaConsumer') as mock:
            mock_consumer = Mock()
            mock.return_value = mock_consumer
            yield mock_consumer
    
    @pytest.fixture
    def speed_layer(self, mock_redis, mock_kafka_consumer):
        """Create SpeedLayer instance with mocks"""
        return SpeedLayer(
            kafka_config={'bootstrap_servers': ['localhost:9092']},
            redis_config={'host': 'localhost', 'port': 6379, 'db': 0}
        )
    
    def test_store_metric(self, speed_layer, mock_redis):
        """Test storing metric in Redis"""
        metric = SpeedMetric(
            ticker='PETR4.SA',
            metric_name='current_price',
            value=31.50,
            timestamp=datetime.now(),
            ttl_seconds=3600
        )
        
        # Test internal _save_to_redis method
        speed_layer._save_to_redis([metric], mock_redis)
        
        # Verify Redis set was called
        assert mock_redis.setex.called or mock_redis.set.called
    
    def test_get_metric(self, speed_layer, mock_redis):
        """Test retrieving metric from Redis"""
        # Mock Redis response
        mock_redis.get.return_value = json.dumps({
            'ticker': 'PETR4.SA',
            'metric_name': 'current_price',
            'value': 31.50,
            'timestamp': '2026-01-01T00:00:00',
            'ttl_seconds': 3600
        }).encode()
        
        metrics = speed_layer.get_current_metrics('PETR4.SA', ['current_price'])
        
        assert isinstance(metrics, dict)
        assert 'current_price' in metrics
        assert metrics['current_price'] == 31.50
        assert mock_redis.get.called
    
    def test_compute_realtime_metrics(self, speed_layer):
        """Test computing real-time metrics"""
        price_data = {
            'ticker': 'PETR4.SA',
            'open': 30.0,
            'close': 31.50,
            'high': 32.0,
            'low': 30.0,
            'volume': 1000000,
            'timestamp': datetime.now().isoformat()
        }
        
        metrics = speed_layer._process_realtime(price_data)
        
        assert isinstance(metrics, list)
        assert all(isinstance(m, SpeedMetric) for m in metrics)
        assert len(metrics) >= 3  # At least 3 metrics
    
    def test_get_time_series(self, speed_layer, mock_redis):
        """Test retrieving time series data"""
        # Mock Redis sorted set response
        mock_redis.zrangebyscore.return_value = [
            b'{"price": 31.0}',
            b'{"price": 31.5}',
            b'{"price": 32.0}'
        ]
        
        ts_data = speed_layer.get_time_series('PETR4.SA', 'price', minutes=60)
        
        assert isinstance(ts_data, list)
        assert len(ts_data) == 3


class TestServingLayer:
    """Tests for Serving Layer"""
    
    @pytest.fixture
    def mock_batch_layer(self):
        """Mock Batch Layer"""
        mock = Mock()
        mock.get_aggregates.return_value = pd.DataFrame({
            'date': pd.date_range('2026-01-01', periods=5),
            'ticker': ['PETR4.SA'] * 5,
            'close': [30.0, 30.5, 31.0, 31.5, 32.0]
        })
        return mock
    
    @pytest.fixture
    def mock_speed_layer(self):
        """Mock Speed Layer"""
        mock = Mock()
        mock.get_current_metrics.return_value = {
            'current_price': 32.50,
            'current_volume': 1000000,
            'daily_pct_change': 3.33
        }
        return mock
    
    @pytest.fixture
    def serving_layer(self, mock_batch_layer, mock_speed_layer):
        """Create ServingLayer instance with mocks"""
        return ServingLayer(
            batch_layer=mock_batch_layer,
            speed_layer=mock_speed_layer
        )
    
    def test_get_ticker_data_historical(self, serving_layer, mock_batch_layer):
        """Test querying historical data (Batch Layer)"""
        result = serving_layer.get_ticker_data(
            ticker='PETR4.SA',
            start_date=datetime(2026, 1, 1),
            end_date=datetime(2026, 1, 10),
            include_realtime=False
        )
        
        assert isinstance(result, QueryResult)
        assert result.source in ['batch', 'speed', 'batch+speed']
        assert result.data is not None
        assert mock_batch_layer.get_aggregates.called
    
    def test_get_ticker_data_with_realtime(self, serving_layer, mock_speed_layer):
        """Test querying data with real-time merge"""
        result = serving_layer.get_ticker_data(
            ticker='PETR4.SA',
            start_date=datetime.now() - timedelta(days=1),
            end_date=datetime.now(),
            include_realtime=True
        )
        
        assert isinstance(result, QueryResult)
        assert result.source in ['batch+speed', 'speed', 'batch', 'merged']
        assert mock_speed_layer.get_current_metrics.called
    
    def test_cache_hit(self, serving_layer):
        """Test cache functionality"""
        # First query - cache miss
        result1 = serving_layer.get_ticker_data(
            ticker='PETR4.SA',
            start_date=datetime(2026, 1, 1),
            end_date=datetime(2026, 1, 10),
            include_realtime=False
        )
        # First call always returns cache_hit=False in QueryResult
        
        # Second query - should use cache
        result2 = serving_layer.get_ticker_data(
            ticker='PETR4.SA',
            start_date=datetime(2026, 1, 1),
            end_date=datetime(2026, 1, 10),
            include_realtime=False
        )
        # Verify second result exists and has same data (cache was used)
        assert result2 is not None
        assert result2.timestamp == result1.timestamp  # Cached result has same timestamp
    
    def test_get_comparison(self, serving_layer, mock_speed_layer):
        """Test comparing multiple tickers"""
        result = serving_layer.get_comparison(['PETR4.SA', 'VALE3.SA'])
        
        assert isinstance(result, QueryResult)
        assert result.source == 'speed'
        assert mock_speed_layer.get_current_metrics.called
    
    def test_merge_data(self, serving_layer):
        """Test data merging logic"""
        historical_df = pd.DataFrame({
            'date': pd.date_range('2026-01-01', periods=3),
            'close': [30.0, 30.5, 31.0]
        })
        
        realtime_data = {
            'current_price': 31.50,
            'volume': 1000000
        }
        
        merged = serving_layer._merge_data(historical_df, realtime_data, 'PETR4.SA')
        
        assert isinstance(merged, dict)
        assert 'ticker' in merged
        assert merged['ticker'] == 'PETR4.SA'
    
    def test_get_health_status(self, serving_layer, mock_batch_layer, mock_speed_layer):
        """Test health status check"""
        # Mock health responses
        mock_batch_layer.health.return_value = True
        mock_speed_layer.health.return_value = True
        
        status = serving_layer.get_health_status()
        
        assert isinstance(status, dict)
        assert 'batch_layer' in status
        assert 'speed_layer' in status
        assert 'cache_size' in status


class TestSpeedMetric:
    """Tests for SpeedMetric dataclass"""
    
    def test_metric_creation(self):
        """Test creating SpeedMetric"""
        metric = SpeedMetric(
            ticker='PETR4.SA',
            metric_name='current_price',
            value=31.50,
            timestamp=datetime.now(),
            ttl_seconds=3600
        )
        
        assert metric.ticker == 'PETR4.SA'
        assert metric.metric_name == 'current_price'
        assert metric.value == 31.50
        assert metric.ttl_seconds == 3600
    
    def test_metric_to_dict(self):
        """Test converting metric to dict"""
        metric = SpeedMetric(
            ticker='PETR4.SA',
            metric_name='current_price',
            value=31.50,
            timestamp=datetime.now(),
            ttl_seconds=3600
        )
        
        metric_dict = metric.to_dict()
        
        assert metric_dict['ticker'] == 'PETR4.SA'
        assert metric_dict['value'] == 31.50
        assert metric_dict['ttl_seconds'] == 3600


class TestQueryResult:
    """Tests for QueryResult dataclass"""
    
    def test_result_creation(self):
        """Test creating QueryResult"""
        df = pd.DataFrame({'col1': [1, 2, 3]})
        
        result = QueryResult(
            data=df,
            source='batch',
            cache_hit=False,
            latency_ms=150.5,
            timestamp=datetime.now()
        )
        
        assert isinstance(result.data, pd.DataFrame)
        assert result.source == 'batch'
        assert not result.cache_hit
        assert result.latency_ms == 150.5
    
    def test_result_to_json(self):
        """Test converting result to JSON"""
        df = pd.DataFrame({'col1': [1, 2, 3]})
        
        result = QueryResult(
            data=df,
            source='batch',
            cache_hit=True,
            latency_ms=50.0,
            timestamp=datetime.now()
        )
        
        json_data = {
            'data': result.data.to_dict('records'),
            'source': result.source,
            'cache_hit': result.cache_hit,
            'latency_ms': result.latency_ms
        }
        
        assert 'data' in json_data
        assert json_data['source'] == 'batch'
        assert json_data['cache_hit'] is True


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
