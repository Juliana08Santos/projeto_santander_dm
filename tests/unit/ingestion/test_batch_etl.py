"""
Unit Tests - Batch ETL Pipeline
Testes para BatchExtractor, BatchTransformer, BatchLoader
"""

import pytest
import pandas as pd
from datetime import datetime, timedelta
import os
import tempfile
import shutil

from src.ingestion.batch_etl_pipeline import (
    BatchExtractor,
    BatchTransformer,
    BatchLoader,
    CheckpointManager,
    BatchMetrics
)
from src.config.batch_config import BatchConfig


class TestBatchExtractor:
    """Tests for BatchExtractor"""
    
    @pytest.fixture
    def extractor(self):
        """Create BatchExtractor instance"""
        config = BatchConfig(
            tickers=['PETR4.SA', 'VALE3.SA'],
            lookback_days=7,
            max_workers=2
        )
        return BatchExtractor(config)
    
    def test_extract_ticker_success(self, extractor):
        """Test extracting data for a ticker"""
        ticker = 'PETR4.SA'
        start_date = datetime.now() - timedelta(days=7)
        end_date = datetime.now()
        
        df = extractor._extract_ticker(ticker, start_date, end_date)
        
        # Verificar DataFrame
        assert df is not None
        assert not df.empty
        assert 'ticker' in df.columns
        assert 'date' in df.columns
        assert all(df['ticker'] == ticker)
    
    def test_extract_invalid_ticker(self, extractor):
        """Test extracting with invalid ticker"""
        ticker = 'INVALID_TICKER'
        start_date = datetime.now() - timedelta(days=7)
        end_date = datetime.now()
        
        df = extractor._extract_ticker(ticker, start_date, end_date)
        
        # Should return None for invalid ticker
        assert df is None or df.empty
    
    def test_extract_all_parallel(self, extractor):
        """Test parallel extraction of all tickers"""
        start_date = datetime.now() - timedelta(days=7)
        end_date = datetime.now()
        
        df = extractor.extract(start_date, end_date)
        
        # Verificar DataFrame combinado
        assert df is not None
        assert not df.empty
        assert 'ticker' in df.columns
        
        # Should have data for both tickers
        tickers = df['ticker'].unique()
        assert len(tickers) >= 1  # At least one ticker succeeded


class TestBatchTransformer:
    """Tests for BatchTransformer"""
    
    @pytest.fixture
    def transformer(self):
        """Create BatchTransformer instance"""
        config = BatchConfig()
        return BatchTransformer(config)
    
    @pytest.fixture
    def sample_data(self):
        """Create sample data for testing"""
        return pd.DataFrame({
            'ticker': ['PETR4.SA'] * 5,
            'date': pd.date_range('2026-01-01', periods=5),
            'open': [30.0, 30.5, 31.0, 30.8, 31.2],
            'high': [31.0, 31.5, 32.0, 31.8, 32.2],
            'low': [29.5, 30.0, 30.5, 30.3, 30.7],
            'close': [30.5, 31.0, 31.5, 31.0, 31.5],
            'volume': [1000000, 1200000, 1100000, 1300000, 1250000]
        })
    
    def test_transform_adds_features(self, transformer, sample_data):
        """Test that transform adds required features"""
        df_transformed = transformer.transform(sample_data)
        
        # Verificar colunas adicionadas
        assert 'daily_return' in df_transformed.columns
        assert 'price_range' in df_transformed.columns
        assert 'avg_price' in df_transformed.columns
        
        # Verificar tipos de dados
        assert df_transformed['daily_return'].dtype == float
        assert df_transformed['price_range'].dtype == float
        assert df_transformed['avg_price'].dtype == float
    
    def test_daily_return_calculation(self, transformer, sample_data):
        """Test daily return calculation"""
        df_transformed = transformer.transform(sample_data)
        
        # First row should have NaN (no previous day)
        assert pd.isna(df_transformed.iloc[0]['daily_return'])
        
        # Second row should have calculated return
        expected_return = (31.0 - 30.5) / 30.5
        actual_return = df_transformed.iloc[1]['daily_return']
        assert abs(actual_return - expected_return) < 0.0001
    
    def test_price_range_calculation(self, transformer, sample_data):
        """Test price range calculation"""
        df_transformed = transformer.transform(sample_data)
        
        # Price range = high - low
        expected_range = 31.0 - 29.5
        actual_range = df_transformed.iloc[0]['price_range']
        assert actual_range == expected_range


class TestBatchLoader:
    """Tests for BatchLoader"""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for testing"""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def loader(self, temp_dir):
        """Create BatchLoader instance"""
        config = BatchConfig(bronze_path=temp_dir, silver_path=temp_dir)
        return BatchLoader(config)
    
    @pytest.fixture
    def sample_data(self):
        """Create sample data for testing"""
        return pd.DataFrame({
            'ticker': ['PETR4.SA'] * 3,
            'date': pd.date_range('2026-01-01', periods=3),
            'close': [30.0, 31.0, 32.0],
            'volume': [1000000, 1100000, 1200000]
        })
    
    def test_load_to_bronze(self, loader, sample_data, temp_dir):
        """Test loading data to bronze layer"""
        execution_date = datetime.now()
        success = loader.load_to_bronze(sample_data, execution_date)
        
        assert success
        
        # Verificar arquivo criado
        files = os.listdir(temp_dir)
        assert len(files) > 0
        assert any('bronze' in f and f.endswith('.parquet') for f in files)
    
    def test_load_to_silver(self, loader, sample_data, temp_dir):
        """Test loading data to silver layer"""
        execution_date = datetime.now()
        success = loader.load_to_silver(sample_data, execution_date)
        
        assert success
        
        # Verificar arquivo criado
        files = os.listdir(temp_dir)
        assert len(files) > 0
        assert any('silver' in f and f.endswith('.parquet') for f in files)
    
    def test_load_empty_dataframe(self, loader):
        """Test loading empty DataFrame"""
        empty_df = pd.DataFrame()
        execution_date = datetime.now()
        
        success = loader.load_to_bronze(empty_df, execution_date)
        assert not success


class TestCheckpointManager:
    """Tests for CheckpointManager"""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for testing"""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def checkpoint_manager(self, temp_dir):
        """Create CheckpointManager instance"""
        checkpoint_file = os.path.join(temp_dir, 'checkpoint.json')
        return CheckpointManager(checkpoint_file)
    
    def test_save_and_load_checkpoint(self, checkpoint_manager):
        """Test saving and loading checkpoint"""
        test_data = {
            'ticker': 'PETR4.SA',
            'last_date': '2026-01-15',
            'records_processed': 1000
        }
        
        # Save checkpoint
        checkpoint_manager.save(test_data)
        
        # Load checkpoint
        loaded_data = checkpoint_manager.load()
        
        assert loaded_data == test_data
    
    def test_load_nonexistent_checkpoint(self, checkpoint_manager):
        """Test loading checkpoint that doesn't exist"""
        loaded_data = checkpoint_manager.load()
        assert loaded_data == {}
    
    def test_clear_checkpoint(self, checkpoint_manager):
        """Test clearing checkpoint"""
        test_data = {'key': 'value'}
        
        checkpoint_manager.save(test_data)
        checkpoint_manager.clear()
        
        loaded_data = checkpoint_manager.load()
        assert loaded_data == {}


class TestBatchMetrics:
    """Tests for BatchMetrics"""
    
    def test_record_metrics(self):
        """Test recording metrics"""
        metrics = BatchMetrics()
        
        metrics.start_time = datetime.now() - timedelta(seconds=10)
        metrics.end_time = datetime.now()
        metrics.records_extracted = 1000
        metrics.records_loaded = 950
        
        summary = metrics.get_summary()
        
        assert summary['records_extracted'] == 1000
        assert summary['records_loaded'] == 950
        assert summary['duration_seconds'] > 0
        assert summary['records_per_second'] > 0
    
    def test_duration_calculation(self):
        """Test duration calculation"""
        metrics = BatchMetrics()
        
        metrics.start_time = datetime.now() - timedelta(seconds=5)
        metrics.end_time = datetime.now()
        
        duration = metrics._get_duration()
        
        assert duration >= 5.0
        assert duration < 6.0  # Should be around 5 seconds
    
    def test_records_per_second(self):
        """Test records per second calculation"""
        metrics = BatchMetrics()
        
        metrics.start_time = datetime.now() - timedelta(seconds=10)
        metrics.end_time = datetime.now()
        metrics.records_loaded = 1000
        
        rps = metrics._get_records_per_second()
        
        assert rps > 0
        assert rps <= 100  # Should be around 100 records/second


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
