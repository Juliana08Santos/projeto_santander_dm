# Multi-Format Data Extraction Framework

**Status**: ✅ IMPLEMENTADO  
**Data**: 2026-02-13  
**GAP**: GAP-007

## Visão Geral

Sistema robusto de extração de dados de múltiplas fontes e formatos, seguindo design pattern Factory e interface unificada.

### Fontes Suportadas

| Fonte | Formatos | Features |
|-------|----------|----------|
| **CSV** | Local, S3, HTTP | Encoding, delimiter, skip rows |
| **SQL** | PostgreSQL, MySQL, SQL Server | CDC, incremental extraction, chunked read |
| **NoSQL** | MongoDB, Elasticsearch | Query DSL, pagination |
| **REST API** | Generic | Pagination, retry, rate limiting, auth |

---

## 🎯 Arquitetura

### Design Pattern: Abstract Factory

```python
# Interface base
BaseExtractor (ABC)
├── extract() -> DataFrame
├── validate_config()
└── get_metadata()

# Implementações concretas
├── CSVExtractor
├── SQLExtractor
├── NoSQLExtractor
└── APIExtractor

# Factory
ExtractorFactory
└── create(source_type, config) -> BaseExtractor
```

### Fluxo de Uso

```mermaid
graph LR
    A[Config] --> B[ExtractorFactory]
    B --> C{Source Type?}
    C -->|CSV| D[CSVExtractor]
    C -->|SQL| E[SQLExtractor]
    C -->|NoSQL| F[NoSQLExtractor]
    C -->|API| G[APIExtractor]
    D --> H[extract]
    E --> H
    F --> H
    G --> H
    H --> I[DataFrame]
```

---

## 📦 CSV Extractor

### Features
- ✅ Local filesystem
- ✅ S3/MinIO buckets
- ✅ HTTP/HTTPS URLs
- ✅ Custom encoding, delimiter
- ✅ Column selection

### Usage

```python
from src.ingestion.extractors import ExtractorFactory, SourceType

# Local file
config = {
    "path": "data/stocks.csv",
    "encoding": "utf-8",
    "delimiter": ",",
    "columns": ["ticker", "price", "volume"]
}
extractor = ExtractorFactory.create(SourceType.CSV, config)
df = extractor.extract()

# S3/MinIO
config = {
    "path": "s3://my-bucket/stocks/2026-02-13.csv",
    "s3_endpoint": "http://localhost:9000",
    "aws_access_key": "minioadmin",
    "aws_secret_key": "minioadmin"
}
extractor = ExtractorFactory.create(SourceType.CSV, config)
df = extractor.extract()

# HTTP URL
config = {
    "path": "https://data.example.com/stocks.csv",
    "timeout": 30
}
extractor = ExtractorFactory.create(SourceType.CSV, config)
df = extractor.extract()
```

---

## 🗄️ SQL Extractor

### Features
- ✅ Multiple databases (PostgreSQL, MySQL, SQL Server)
- ✅ SQLAlchemy connection strings
- ✅ **CDC (Change Data Capture)** - Incremental extraction
- ✅ Chunked reading for large datasets
- ✅ Parameterized queries

### Usage

```python
# Full extraction
config = {
    "connection_string": "postgresql://user:pass@localhost:5432/stocks",
    "query": "SELECT * FROM stock_prices WHERE date > %(start_date)s",
    "params": {"start_date": "2026-01-01"},
    "chunksize": 10000
}
extractor = ExtractorFactory.create(SourceType.SQL, config)
df = extractor.extract()

# Incremental extraction (CDC)
config = {
    "connection_string": "postgresql://user:pass@localhost:5432/stocks",
    "table": "stock_prices",
    "incremental": True,
    "timestamp_column": "updated_at",
    "last_extracted_value": "2026-02-12 23:59:59"
}
extractor = ExtractorFactory.create(SourceType.SQL, config)
df = extractor.extract()

# Get checkpoint for next run
checkpoint = extractor.get_checkpoint()
print(f"Last timestamp: {checkpoint}")
```

### CDC (Change Data Capture)

```python
# Pipeline com checkpoint
from datetime import datetime
import json

class IncrementalPipeline:
    def __init__(self, checkpoint_file="checkpoint.json"):
        self.checkpoint_file = checkpoint_file
    
    def load_checkpoint(self):
        try:
            with open(self.checkpoint_file, 'r') as f:
                return json.load(f)["last_timestamp"]
        except FileNotFoundError:
            return None
    
    def save_checkpoint(self, timestamp):
        with open(self.checkpoint_file, 'w') as f:
            json.dump({"last_timestamp": str(timestamp)}, f)
    
    def run(self):
        last_timestamp = self.load_checkpoint()
        
        config = {
            "connection_string": "postgresql://...",
            "table": "stock_prices",
            "incremental": True,
            "timestamp_column": "updated_at",
            "last_extracted_value": last_timestamp
        }
        
        extractor = ExtractorFactory.create(SourceType.SQL, config)
        df = extractor.extract()
        
        print(f"Extracted {len(df)} new/updated rows")
        
        # Save checkpoint
        if not df.empty:
            new_checkpoint = extractor.get_checkpoint()
            self.save_checkpoint(new_checkpoint)
```

---

## 📊 NoSQL Extractor

### Features
- ✅ **MongoDB**: Collections, aggregation pipeline
- ✅ **Elasticsearch**: Query DSL, full-text search
- ✅ Authentication
- ✅ Pagination

### Usage

#### MongoDB

```python
config = {
    "database_type": "mongodb",
    "host": "localhost",
    "port": 27017,
    "database": "stocks",
    "collection": "prices",
    "query": {"ticker": "PETR4.SA", "date": {"$gte": "2026-01-01"}},
    "limit": 10000
}
extractor = ExtractorFactory.create(SourceType.NOSQL, config)
df = extractor.extract()

# With authentication
config["username"] = "admin"
config["password"] = "secret"
```

#### Elasticsearch

```python
config = {
    "database_type": "elasticsearch",
    "host": "localhost",
    "port": 9200,
    "database": "stocks-2026",
    "query": {
        "bool": {
            "must": [
                {"match": {"ticker": "PETR4"}},
                {"range": {"date": {"gte": "2026-01-01"}}}
            ]
        }
    },
    "limit": 10000
}
extractor = ExtractorFactory.create(SourceType.NOSQL, config)
df = extractor.extract()
```

---

## 🌐 REST API Extractor

### Features
- ✅ **Authentication**: API Key, Bearer token, Basic auth
- ✅ **Pagination**: Offset, page-based, cursor-based
- ✅ **Rate limiting**: Configurable requests/second
- ✅ **Retry**: Exponential backoff
- ✅ **Timeout**: Configurable

### Usage

#### API Key Authentication

```python
config = {
    "base_url": "https://api.example.com",
    "endpoint": "/v1/stocks",
    "auth_type": "api_key",
    "api_key": "your-api-key-here",
    "api_key_header": "X-API-Key",
    "params": {"ticker": "PETR4"}
}
extractor = ExtractorFactory.create(SourceType.API, config)
df = extractor.extract()
```

#### Bearer Token (OAuth)

```python
config = {
    "base_url": "https://api.example.com",
    "endpoint": "/v1/stocks",
    "auth_type": "bearer",
    "bearer_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
extractor = ExtractorFactory.create(SourceType.API, config)
df = extractor.extract()
```

#### Pagination (Page-based)

```python
config = {
    "base_url": "https://api.example.com",
    "endpoint": "/v1/stocks",
    "auth_type": "api_key",
    "api_key": "your-api-key",
    "pagination": True,
    "pagination_type": "page",
    "page_param": "page",
    "page_size_param": "limit",
    "page_size": 100
}
extractor = ExtractorFactory.create(SourceType.API, config)
df = extractor.extract()  # Fetches all pages automatically
```

#### Rate Limiting & Retry

```python
config = {
    "base_url": "https://api.example.com",
    "endpoint": "/v1/stocks",
    "auth_type": "api_key",
    "api_key": "your-api-key",
    "rate_limit": 10,        # 10 requests/second
    "max_retries": 3,        # Retry up to 3 times
    "retry_delay": 2         # 2s initial delay (exponential backoff)
}
extractor = ExtractorFactory.create(SourceType.API, config)
df = extractor.extract()
```

---

## 🔧 Extending with Custom Extractors

### Create Custom Extractor

```python
from src.ingestion.extractors import BaseExtractor, ExtractorFactory, SourceType
import pandas as pd

class CustomFTPExtractor(BaseExtractor):
    """Extract data from FTP server"""
    
    def validate_config(self) -> None:
        if "host" not in self.config:
            raise ValueError("Config 'host' is required")
        
        if "filename" not in self.config:
            raise ValueError("Config 'filename' is required")
    
    def extract(self) -> pd.DataFrame:
        host = self.config["host"]
        filename = self.config["filename"]
        
        # Your FTP extraction logic here
        # ...
        
        return df
    
    def get_metadata(self) -> dict:
        metadata = super().get_metadata()
        metadata.update({
            "source_type": "FTP",
            "host": self.config["host"]
        })
        return metadata

# Register
ExtractorFactory.register(SourceType.FTP, CustomFTPExtractor)

# Use
config = {"host": "ftp.example.com", "filename": "data.csv"}
extractor = ExtractorFactory.create(SourceType.FTP, config)
df = extractor.extract()
```

---

## 🧪 Testing

### Run Unit Tests

```bash
# All extractor tests
pytest tests/unit/ingestion/test_extractors.py -v

# Specific test
pytest tests/unit/ingestion/test_extractors.py::test_csv_extractor_local_file -v

# With coverage
pytest tests/unit/ingestion/test_extractors.py -v --cov=src.ingestion.extractors --cov-report=html
```

### Integration Test Example

```python
# tests/integration/test_extractor_pipeline.py

def test_csv_to_postgres_pipeline():
    """Extract from CSV and load to PostgreSQL"""
    
    # Step 1: Extract
    csv_config = {"path": "test_data/stocks.csv"}
    extractor = ExtractorFactory.create(SourceType.CSV, csv_config)
    df = extractor.extract()
    
    # Step 2: Transform (example)
    df['timestamp'] = pd.to_datetime(df['date'])
    
    # Step 3: Load
    sql_config = {
        "connection_string": "postgresql://test:test@localhost/test_db",
        "table": "stock_prices"
    }
    df.to_sql("stock_prices", create_engine(sql_config["connection_string"]), if_exists="append", index=False)
    
    # Step 4: Validate
    sql_extractor = ExtractorFactory.create(SourceType.SQL, {
        "connection_string": sql_config["connection_string"],
        "query": "SELECT COUNT(*) as count FROM stock_prices"
    })
    result = sql_extractor.extract()
    
    assert result.iloc[0]["count"] == len(df)
```

---

## 📊 Impacto no Projeto

### Requisito 1 (Extração de Dados): 95% → 100% (+5%)

**Antes**:
- ✅ Yahoo Finance API (json)
- ✅ BCB API (json)
- ❌ CSV
- ❌ SQL databases
- ❌ NoSQL

**Depois**:
- ✅ Yahoo Finance API (json)
- ✅ BCB API (json)
- ✅ **CSV (local, S3, HTTP)** ✨
- ✅ **SQL (PostgreSQL, MySQL, SQL Server)** ✨
- ✅ **NoSQL (MongoDB, Elasticsearch)** ✨
- ✅ **Generic REST API** ✨

**Score Geral**: 93% → **94%** (+1 ponto)

---

## 🔐 Security Considerations

### Secrets Management

```python
import os
from dotenv import load_dotenv

load_dotenv()

# Good: Environment variables
config = {
    "connection_string": os.getenv("SQL_CONN_STRING"),
    "aws_access_key": os.getenv("AWS_ACCESS_KEY"),
    "aws_secret_key": os.getenv("AWS_SECRET_KEY")
}

# Bad: Hardcoded
config = {
    "connection_string": "postgresql://user:password@localhost/db"  # ❌ Don't do this
}
```

### Audit Logging

```python
from src.security.audit_logger import get_audit_logger

audit = get_audit_logger()

# Log extraction operations
audit.log(
    user_id="user_123",
    username="data_engineer",
    action="extract_data",
    resource="s3://sensitive-bucket/customer_data.csv",
    success=True,
    details={"rows_extracted": len(df)}
)
```

---

## 📚 References

- **Factory Pattern**: https://refactoring.guru/design-patterns/factory-method
- **CDC**: https://en.wikipedia.org/wiki/Change_data_capture
- **SQLAlchemy**: https://docs.sqlalchemy.org/
- **Pandas**: https://pandas.pydata.org/docs/
- **Boto3 (S3)**: https://boto3.amazonaws.com/v1/documentation/api/latest/guide/s3.html

---

## 👥 Contributors

- Equipe Santander Data Engineering
- Data: 2026-02-13
- Gap implementado: GAP-007
