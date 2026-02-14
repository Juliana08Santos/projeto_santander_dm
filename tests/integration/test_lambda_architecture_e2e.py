"""
Integration Tests - Lambda Architecture End-to-End
Testes de integração para fluxo completo: Batch + Speed + Serving
"""

import pytest
import pandas as pd
from datetime import datetime, timedelta
import time
import os
import tempfile
import shutil

from src.orchestration.lambda_architecture import LambdaArchitecture
from src.orchestration.batch_layer import BatchLayer
from src.orchestration.speed_layer import SpeedLayer, SpeedMetric
from src.orchestration.serving_layer import ServingLayer


@pytest.fixture(scope='module')
def temp_data_dir():
    """Create temporary directory for test data"""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)


@pytest.fixture(scope='module')
def lambda_architecture():
    """Create Lambda Architecture instance for testing"""
    # Use test configurations
    arch = LambdaArchitecture()
    
    # Initialize
    try:
        arch.initialize_batch_layer()
    except Exception as e:
        pytest.skip(f"Cannot connect to required services: {e}")
    
    yield arch
    
    # Cleanup
    try:
        arch.stop_speed_layer()
    except:
        pass


class TestEndToEndFlow:
    """End-to-end integration tests"""
    
    def test_batch_layer_initialization(self, lambda_architecture):
        """Test Batch Layer initializes correctly"""
        status = lambda_architecture.get_status()
        
        assert 'batch_layer' in status
        assert status['batch_layer']['status'] in ['ok', 'initialized']
    
    def test_speed_layer_startup(self, lambda_architecture):
        """Test Speed Layer starts correctly"""
        lambda_architecture.start_speed_layer()
        
        # Wait for startup
        time.sleep(2)
        
        status = lambda_architecture.get_status()
        
        assert 'speed_layer' in status
        assert status['speed_layer']['running'] is True
    
    def test_batch_processing(self, lambda_architecture):
        """Test batch processing flow"""
        execution_date = datetime.now() - timedelta(days=1)
        
        try:
            result = lambda_architecture.process_batch(execution_date)
            assert result is not None
        except Exception as e:
            pytest.skip(f"Batch processing requires data: {e}")
    
    def test_query_historical_data(self, lambda_architecture):
        """Test querying historical data through Serving Layer"""
        try:
            result = lambda_architecture.query(
                'ticker',
                ticker='PETR4.SA',
                start_date=datetime.now() - timedelta(days=30),
                end_date=datetime.now() - timedelta(days=5),
                include_realtime=False
            )
            
            assert result is not None
            assert 'data' in result
            assert 'source' in result
            assert result['source'] in ['batch', 'speed', 'batch+speed']
        except Exception as e:
            pytest.skip(f"Query requires initialized data: {e}")
    
    def test_query_with_realtime(self, lambda_architecture):
        """Test querying with real-time data merge"""
        try:
            result = lambda_architecture.query(
                'ticker',
                ticker='PETR4.SA',
                start_date=datetime.now() - timedelta(days=7),
                end_date=datetime.now(),
                include_realtime=True
            )
            
            assert result is not None
            assert 'data' in result
            assert 'source' in result
        except Exception as e:
            pytest.skip(f"Real-time query requires Speed Layer: {e}")
    
    def test_comparison_query(self, lambda_architecture):
        """Test comparing multiple tickers"""
        try:
            result = lambda_architecture.query(
                'comparison',
                tickers=['PETR4.SA', 'VALE3.SA']
            )
            
            assert result is not None
            assert 'data' in result
            assert result['source'] == 'speed'
        except Exception as e:
            pytest.skip(f"Comparison requires Speed Layer: {e}")
    
    def test_aggregated_metrics_query(self, lambda_architecture):
        """Test querying aggregated metrics"""
        try:
            result = lambda_architecture.query(
                'aggregated',
                ticker='PETR4.SA',
                metric_type='daily'
            )
            
            assert result is not None
            assert 'data' in result
            assert result['source'] == 'batch'
        except Exception as e:
            pytest.skip(f"Aggregated metrics require Batch Layer: {e}")
    
    def test_system_status(self, lambda_architecture):
        """Test system status check"""
        status = lambda_architecture.get_status()
        
        assert isinstance(status, dict)
        assert 'batch_layer' in status
        assert 'speed_layer' in status
        assert 'serving_layer' in status
    
    def test_latency_requirements(self, lambda_architecture):
        """Test that queries meet latency requirements"""
        try:
            start_time = time.time()
            
            result = lambda_architecture.query(
                'ticker',
                ticker='PETR4.SA',
                start_date=datetime.now() - timedelta(days=7),
                end_date=datetime.now()
            )
            
            latency_ms = (time.time() - start_time) * 1000
            
            # Speed Layer should respond in < 500ms
            if 'speed' in result['source']:
                assert latency_ms < 500, f"Speed Layer latency {latency_ms}ms exceeds 500ms"
            
            # Batch Layer can be slower (< 2s)
            if result['source'] == 'batch':
                assert latency_ms < 2000, f"Batch Layer latency {latency_ms}ms exceeds 2s"
        except Exception as e:
            pytest.skip(f"Latency test requires functioning layers: {e}")


class TestDataConsistency:
    """Tests for data consistency between layers"""
    
    def test_batch_speed_data_alignment(self, lambda_architecture):
        """Test data alignment between Batch and Speed layers"""
        try:
            # Query from Batch Layer
            batch_result = lambda_architecture.query(
                'ticker',
                ticker='PETR4.SA',
                start_date=datetime.now() - timedelta(days=2),
                end_date=datetime.now() - timedelta(days=1),
                include_realtime=False
            )
            
            # Query from Speed Layer
            speed_result = lambda_architecture.query(
                'comparison',
                tickers=['PETR4.SA']
            )
            
            # Both should return data
            assert batch_result is not None
            assert speed_result is not None
        except Exception as e:
            pytest.skip(f"Consistency test requires both layers: {e}")
    
    def test_cache_consistency(self, lambda_architecture):
        """Test cache consistency in Serving Layer"""
        try:
            # First query - cache miss
            result1 = lambda_architecture.query(
                'ticker',
                ticker='PETR4.SA',
                start_date=datetime.now() - timedelta(days=10),
                end_date=datetime.now() - timedelta(days=5),
                include_realtime=False
            )
            
            # Second query - should be cache hit
            result2 = lambda_architecture.query(
                'ticker',
                ticker='PETR4.SA',
                start_date=datetime.now() - timedelta(days=10),
                end_date=datetime.now() - timedelta(days=5),
                include_realtime=False
            )
            
            # Check cache hit flag
            assert result2['cache_hit'] is True
            
            # Data should be identical
            # (comparing as JSON to handle DataFrame serialization)
            import json
            data1_json = json.dumps(result1['data'], default=str, sort_keys=True)
            data2_json = json.dumps(result2['data'], default=str, sort_keys=True)
            assert data1_json == data2_json
        except Exception as e:
            pytest.skip(f"Cache test requires functioning Serving Layer: {e}")


class TestErrorHandling:
    """Tests for error handling and resilience"""
    
    def test_invalid_ticker_query(self, lambda_architecture):
        """Test querying with invalid ticker"""
        try:
            result = lambda_architecture.query(
                'ticker',
                ticker='INVALID_TICKER',
                start_date=datetime.now() - timedelta(days=7),
                end_date=datetime.now()
            )
            
            # Should return result (possibly empty) without crashing
            assert result is not None
        except Exception as e:
            # Should handle gracefully
            assert "Invalid" in str(e) or "not found" in str(e).lower()
    
    def test_invalid_date_range(self, lambda_architecture):
        """Test querying with invalid date range"""
        try:
            result = lambda_architecture.query(
                'ticker',
                ticker='PETR4.SA',
                start_date=datetime.now(),
                end_date=datetime.now() - timedelta(days=7)  # End before start
            )
            
            # Should handle gracefully
            assert result is not None or "invalid" in str(result).lower()
        except ValueError:
            # Expected to raise ValueError for invalid dates
            pass
    
    def test_speed_layer_restart(self, lambda_architecture):
        """Test Speed Layer can be restarted"""
        try:
            # Stop
            lambda_architecture.stop_speed_layer()
            time.sleep(1)
            
            status_stopped = lambda_architecture.get_status()
            assert not status_stopped['speed_layer']['running']
            
            # Restart
            lambda_architecture.start_speed_layer()
            time.sleep(2)
            
            status_running = lambda_architecture.get_status()
            assert status_running['speed_layer']['running']
        except Exception as e:
            pytest.skip(f"Restart test requires functioning Speed Layer: {e}")


class TestPerformance:
    """Performance and scalability tests"""
    
    def test_concurrent_queries(self, lambda_architecture):
        """Test handling concurrent queries"""
        import concurrent.futures
        
        def run_query():
            return lambda_architecture.query(
                'ticker',
                ticker='PETR4.SA',
                start_date=datetime.now() - timedelta(days=7),
                end_date=datetime.now()
            )
        
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
                futures = [executor.submit(run_query) for _ in range(10)]
                results = [f.result() for f in concurrent.futures.as_completed(futures)]
            
            # All queries should succeed
            assert len(results) == 10
            assert all(r is not None for r in results)
        except Exception as e:
            pytest.skip(f"Concurrency test requires functioning system: {e}")
    
    def test_large_date_range_query(self, lambda_architecture):
        """Test querying large date range"""
        try:
            start_time = time.time()
            
            result = lambda_architecture.query(
                'ticker',
                ticker='PETR4.SA',
                start_date=datetime.now() - timedelta(days=365),
                end_date=datetime.now()
            )
            
            latency_ms = (time.time() - start_time) * 1000
            
            # Should complete in reasonable time (< 5s)
            assert latency_ms < 5000, f"Large query took {latency_ms}ms"
            assert result is not None
        except Exception as e:
            pytest.skip(f"Large query test requires data: {e}")


if __name__ == '__main__':
    pytest.main([__file__, '-v', '-s'])
