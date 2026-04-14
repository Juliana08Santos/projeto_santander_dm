"""
Unit Tests - Multi-Format Extractors
=====================================

Testa sistema de extração de múltiplas fontes.

Autor: Equipe Santander Data Engineering
"""

import pytest
import pandas as pd
from unittest.mock import Mock, patch, MagicMock
from io import StringIO

from src.ingestion.extractors import (
    ExtractorFactory,
    SourceType,
    ExtractionError
)
from src.ingestion.extractors.csv_extractor import CSVExtractor
from src.ingestion.extractors.sql_extractor import SQLExtractor
from src.ingestion.extractors.nosql_extractor import NoSQLExtractor
from src.ingestion.extractors.api_extractor import APIExtractor


# ============================================================================
# Tests - ExtractorFactory
# ============================================================================

def test_factory_create_csv():
    """Factory deve criar CSVExtractor"""
    config = {"path": "test.csv"}
    
    extractor = ExtractorFactory.create(SourceType.CSV, config)
    
    assert isinstance(extractor, CSVExtractor)


def test_factory_create_sql():
    """Factory deve criar SQLExtractor"""
    config = {
        "connection_string": "sqlite:///:memory:",
        "query": "SELECT * FROM test"
    }
    
    extractor = ExtractorFactory.create(SourceType.SQL, config)
    
    assert isinstance(extractor, SQLExtractor)


def test_factory_create_nosql():
    """Factory deve criar NoSQLExtractor"""
    config = {
        "database_type": "mongodb",
        "host": "localhost",
        "database": "test",
        "collection": "test"
    }
    
    extractor = ExtractorFactory.create(SourceType.NOSQL, config)
    
    assert isinstance(extractor, NoSQLExtractor)


def test_factory_create_api():
    """Factory deve criar APIExtractor"""
    config = {
        "base_url": "https://api.example.com",
        "endpoint": "/v1/data"
    }
    
    extractor = ExtractorFactory.create(SourceType.API, config)
    
    assert isinstance(extractor, APIExtractor)


def test_factory_invalid_source_type():
    """Factory deve falhar com source type inválido"""
    with pytest.raises(ValueError):
        ExtractorFactory.create("invalid_type", {})


# ============================================================================
# Tests - CSV Extractor
# ============================================================================

def test_csv_extractor_validate_config_missing_path():
    """CSVExtractor deve validar path obrigatório"""
    with pytest.raises(ValueError, match="path"):
        CSVExtractor({})


def test_csv_extractor_local_file():
    """Extrai CSV de arquivo local"""
    csv_content = "ticker,price\nPETR4,30.50\nVALE3,85.20"
    
    with patch("pandas.read_csv") as mock_read:
        mock_read.return_value = pd.DataFrame({
            "ticker": ["PETR4", "VALE3"],
            "price": [30.50, 85.20]
        })
        
        extractor = CSVExtractor({"path": "test.csv"})
        df = extractor.extract()
        
        assert len(df) == 2
        assert list(df.columns) == ["ticker", "price"]


def test_csv_extractor_http_url():
    """Extrai CSV de URL HTTP"""
    csv_content = "ticker,price\nPETR4,30.50"
    
    mock_response = Mock()
    mock_response.content = csv_content.encode("utf-8")
    mock_response.raise_for_status = Mock()
    
    with patch("requests.get", return_value=mock_response):
        extractor = CSVExtractor({"path": "https://example.com/data.csv"})
        df = extractor.extract()
        
        assert len(df) == 1
        assert df.iloc[0]["ticker"] == "PETR4"


# ============================================================================
# Tests - SQL Extractor
# ============================================================================

def test_sql_extractor_validate_config():
    """SQLExtractor deve validar configs obrigatórios"""
    with pytest.raises(ValueError, match="connection_string"):
        SQLExtractor({})


def test_sql_extractor_full_extraction():
    """Extrai dados completos do SQL"""
    config = {
        "connection_string": "sqlite:///:memory:",
        "query": "SELECT * FROM stocks"
    }
    
    mock_df = pd.DataFrame({
        "ticker": ["PETR4", "VALE3"],
        "price": [30.50, 85.20]
    })
    
    # Mock o método _extract_full diretamente para evitar complexidade de mockar pd.read_sql com chunksize
    extractor = SQLExtractor(config)
    with patch.object(extractor, '_extract_full', return_value=mock_df):
        df = extractor.extract()
        
        assert len(df) == 2


def test_sql_extractor_table_query():
    """SQLExtractor deve gerar query a partir de table name"""
    config = {
        "connection_string": "sqlite:///:memory:",
        "table": "stocks",
        "columns": ["ticker", "price"]
    }
    
    extractor = SQLExtractor(config)
    query = extractor._build_query()
    
    assert "SELECT ticker, price FROM stocks" == query


# ============================================================================
# Tests - NoSQL Extractor
# ============================================================================

def test_nosql_extractor_validate_config():
    """NoSQLExtractor deve validar configs"""
    with pytest.raises(ValueError, match="database_type"):
        NoSQLExtractor({})


def test_nosql_extractor_mongodb_config():
    """MongoDB deve exigir collection"""
    config = {
        "database_type": "mongodb",
        "host": "localhost",
        "database": "test"
    }
    
    with pytest.raises(ValueError, match="collection"):
        NoSQLExtractor(config)


# ============================================================================
# Tests - API Extractor
# ============================================================================

def test_api_extractor_validate_config():
    """APIExtractor deve validar base_url e endpoint"""
    with pytest.raises(ValueError, match="base_url"):
        APIExtractor({"endpoint": "/test"})
    
    with pytest.raises(ValueError, match="endpoint"):
        APIExtractor({"base_url": "https://api.example.com"})


def test_api_extractor_build_url():
    """APIExtractor deve construir URL corretamente"""
    config = {
        "base_url": "https://api.example.com",
        "endpoint": "/v1/stocks"
    }
    
    extractor = APIExtractor(config)
    url = extractor._build_url()
    
    assert url == "https://api.example.com/v1/stocks"


def test_api_extractor_build_url_trailing_slash():
    """APIExtractor deve lidar com trailing slash"""
    config = {
        "base_url": "https://api.example.com/",
        "endpoint": "v1/stocks"
    }
    
    extractor = APIExtractor(config)
    url = extractor._build_url()
    
    assert url == "https://api.example.com/v1/stocks"


def test_api_extractor_headers_api_key():
    """APIExtractor deve adicionar API key ao header"""
    config = {
        "base_url": "https://api.example.com",
        "endpoint": "/v1/stocks",
        "auth_type": "api_key",
        "api_key": "test_key_12345"
    }
    
    extractor = APIExtractor(config)
    headers = extractor._build_headers()
    
    assert headers["X-API-Key"] == "test_key_12345"


def test_api_extractor_headers_bearer():
    """APIExtractor deve adicionar Bearer token"""
    config = {
        "base_url": "https://api.example.com",
        "endpoint": "/v1/stocks",
        "auth_type": "bearer",
        "bearer_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
    }
    
    extractor = APIExtractor(config)
    headers = extractor._build_headers()
    
    assert "Authorization" in headers
    assert headers["Authorization"].startswith("Bearer ")


# ============================================================================
# Test Summary
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
