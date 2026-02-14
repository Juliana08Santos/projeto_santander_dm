# Quick Start - Novos Componentes

## 🔐 GAP-003: Segurança & RBAC

### Setup Rápido

```bash
# 1. Configurar PostgreSQL RLS
psql -U postgres -d stocks_db -f scripts/setup/04_setup_postgres_rls.sql

# 2. Executar testes
pytest tests/unit/security/test_rbac_manager.py -v

# ✅ 24 tests passando
```

### Uso Básico - RBAC

```python
from src.security.rbac_manager import RBACManager, Role, Permission, User

# Create user
user = User(
    id="user_123",
    username="analyst",
    role=Role.ANALYST,
    email="analyst@santander.com.br",
    ip_address="192.168.1.100"
)

# Check permissions
rbac = RBACManager()
can_read = rbac.check_permission(user, Permission.READ_SILVER)  # True
can_write = rbac.check_permission(user, Permission.WRITE_SILVER)  # False

# Check layers
accessible_layers = rbac.get_accessible_layers(user)  # ['silver', 'gold']
```

### Uso Básico - Audit Logger

```python
from src.security.audit_logger import get_audit_logger

# Initialize
audit = get_audit_logger("postgresql://user:pass@localhost/stocks")

# Log operation
log_id = audit.log(
    user_id="user_123",
    username="analyst",
    action="read_data",
    resource="silver.stock_prices",
    ip_address="192.168.1.100",
    success=True,
    details={"rows": 1000}
)

# Get user activity (LGPD Art. 18)
activity = audit.get_user_activity(user_id="user_123", days=30)

# Delete old logs (LGPD Art. 16 - 2 years retention)
deleted = audit.delete_old_logs(retention_days=730)
```

### Uso Básico - Decorators

```python
from src.security.decorators import require_permission, audit_action
from src.security.rbac_manager import Permission, User
from fastapi import Depends

# Initialize security
from src.security.decorators import init_security
init_security("postgresql://user:pass@localhost/stocks")

# FastAPI endpoint with RBAC
@app.get("/api/silver/data")
@require_permission(Permission.READ_SILVER)
async def read_silver_data(user: User = Depends(get_current_user)):
    return {"data": []}

# Flask route with audit
@app.route("/api/delete", methods=["DELETE"])
@require_permission(Permission.DELETE_DATA)
@audit_action("delete_data", "gold.metrics")
def delete_data():
    return {"status": "deleted"}
```

---

## 📊 GAP-007: Multi-Format Extraction

### Setup Rápido

```bash
# 1. Instalar dependências
pip install boto3 pymongo elasticsearch

# 2. Testar factory
python -c "from src.ingestion.extractors import ExtractorFactory, SourceType; print(ExtractorFactory.list_supported_sources())"

# ✅ [SourceType.CSV, SourceType.SQL, SourceType.NOSQL, SourceType.API]
```

### Exemplo 1: CSV do S3/MinIO

```python
from src.ingestion.extractors import ExtractorFactory, SourceType

config = {
    "path": "s3://my-bucket/stocks/2026-02-13.csv",
    "s3_endpoint": "http://localhost:9000",
    "aws_access_key": "minioadmin",
    "aws_secret_key": "minioadmin",
    "encoding": "utf-8",
    "delimiter": ","
}

extractor = ExtractorFactory.create(SourceType.CSV, config)
df = extractor.extract()

print(f"Extracted {len(df)} rows from S3")
print(df.head())
```

### Exemplo 2: SQL Incremental (CDC)

```python
from src.ingestion.extractors import ExtractorFactory, SourceType
import json

# Load checkpoint
try:
    with open('checkpoint.json', 'r') as f:
        checkpoint = json.load(f)
        last_timestamp = checkpoint.get("last_timestamp")
except FileNotFoundError:
    last_timestamp = None

# Extract incremental
config = {
    "connection_string": "postgresql://user:pass@localhost:5432/stocks",
    "table": "stock_prices",
    "incremental": True,
    "timestamp_column": "updated_at",
    "last_extracted_value": last_timestamp,
    "chunksize": 10000
}

extractor = ExtractorFactory.create(SourceType.SQL, config)
df = extractor.extract()

print(f"Extracted {len(df)} new/updated rows")

# Save checkpoint for next run
if not df.empty:
    new_checkpoint = extractor.get_checkpoint()
    with open('checkpoint.json', 'w') as f:
        json.dump({"last_timestamp": str(new_checkpoint)}, f)
    print(f"Checkpoint saved: {new_checkpoint}")
```

### Exemplo 3: MongoDB

```python
from src.ingestion.extractors import ExtractorFactory, SourceType

config = {
    "database_type": "mongodb",
    "host": "localhost",
    "port": 27017,
    "database": "stocks",
    "collection": "prices",
    "query": {
        "ticker": "PETR4.SA",
        "date": {"$gte": "2026-01-01"}
    },
    "limit": 10000
}

extractor = ExtractorFactory.create(SourceType.NOSQL, config)
df = extractor.extract()

print(f"Extracted {len(df)} documents from MongoDB")
```

### Exemplo 4: REST API com Paginação

```python
from src.ingestion.extractors import ExtractorFactory, SourceType

config = {
    "base_url": "https://api.example.com",
    "endpoint": "/v1/stocks",
    "auth_type": "api_key",
    "api_key": "your-api-key-here",
    "api_key_header": "X-API-Key",
    
    # Pagination
    "pagination": True,
    "pagination_type": "page",
    "page_size": 100,
    
    # Rate limiting & retry
    "rate_limit": 10,      # 10 requests/second
    "max_retries": 3,
    "retry_delay": 2,
    
    # Query params
    "params": {
        "ticker": "PETR4",
        "start_date": "2026-01-01"
    }
}

extractor = ExtractorFactory.create(SourceType.API, config)
df = extractor.extract()  # Fetches all pages automatically

print(f"Extracted {len(df)} records from API")
print(f"Total pages fetched: {len(df) // 100 + 1}")
```

### Exemplo 5: Custom Extractor

```python
from src.ingestion.extractors import BaseExtractor, ExtractorFactory, SourceType
from enum import Enum
import pandas as pd

# Define new source type
class MySourceType(Enum):
    FTP = "ftp"

# Extend SourceType
SourceType.FTP = MySourceType.FTP

# Create custom extractor
class FTPExtractor(BaseExtractor):
    def validate_config(self):
        if "host" not in self.config:
            raise ValueError("Config 'host' is required")
    
    def extract(self) -> pd.DataFrame:
        # Your FTP logic here
        data = []  # Extract from FTP
        return pd.DataFrame(data)

# Register
ExtractorFactory.register(SourceType.FTP, FTPExtractor)

# Use
config = {"host": "ftp.example.com", "path": "/data/stocks.csv"}
extractor = ExtractorFactory.create(SourceType.FTP, config)
df = extractor.extract()
```

---

## 🔄 Pipeline Completo (Extract → Transform → Load)

```python
from src.ingestion.extractors import ExtractorFactory, SourceType
from src.security.audit_logger import get_audit_logger
import pandas as pd

# 1. EXTRACT (CSV do S3)
csv_config = {
    "path": "s3://my-bucket/raw/stocks.csv",
    "s3_endpoint": "http://localhost:9000",
    "aws_access_key": "minioadmin",
    "aws_secret_key": "minioadmin"
}
extractor = ExtractorFactory.create(SourceType.CSV, csv_config)
df = extractor.extract()

# 2. TRANSFORM
df['timestamp'] = pd.to_datetime(df['date'])
df['price_usd'] = df['price_brl'] / 5.0  # Conversão BRL → USD

# 3. LOAD (PostgreSQL)
from sqlalchemy import create_engine
engine = create_engine("postgresql://user:pass@localhost/stocks")
df.to_sql("stock_prices", engine, if_exists="append", index=False)

# 4. AUDIT
audit = get_audit_logger("postgresql://user:pass@localhost/stocks")
audit.log(
    user_id="etl_job",
    username="system",
    action="etl_pipeline",
    resource="stock_prices",
    success=True,
    details={
        "source": "s3://my-bucket/raw/stocks.csv",
        "rows_processed": len(df),
        "destination": "postgresql.stock_prices"
    }
)

print(f"✅ Pipeline complete: {len(df)} rows processed")
```

---

## 📚 Documentação Completa

- **RBAC & Security**: [docs/compliance/LGPD.md](docs/compliance/LGPD.md)
- **Multi-Format Extraction**: [docs/guides/MULTI_FORMAT_EXTRACTION.md](docs/guides/MULTI_FORMAT_EXTRACTION.md)
- **Import Migration**: [docs/IMPORT_MIGRATION_GUIDE.md](docs/IMPORT_MIGRATION_GUIDE.md)
- **ROADMAP**: [ROADMAP_IMPLEMENTACAO.md](ROADMAP_IMPLEMENTACAO.md)

---

## 🧪 Testes

```bash
# Security tests (24 passing)
pytest tests/unit/security/test_rbac_manager.py -v

# Extractor tests
pytest tests/unit/ingestion/test_extractors.py -v

# All tests with coverage
pytest tests/unit/ -v --cov=src --cov-report=html

# View coverage
# Open: htmlcov/index.html
```

---

## 🚀 Deploy

### Local Development

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Setup PostgreSQL RLS
scripts/setup/04_setup_postgres_rls.sql

# 3. Run tests
pytest tests/unit/security/ -v

# 4. Start API (opcional)
uvicorn src.api.main:app --reload
```

### Docker Swarm

```bash
# 1. Initialize Swarm
docker swarm init

# 2. Deploy stack (includes security)
docker stack deploy -c swarm-stack.yml santander

# 3. Verify
docker service ls
```

---

## 📈 Status do Projeto

| Componente | Status | Testes | Score |
|------------|--------|--------|-------|
| GAP-001: Batch ETL | ✅ | 100% | - |
| GAP-002: Lambda Arch | ✅ | 100% | - |
| **GAP-003: RBAC** | ✅ | **24/30** | **+25%** |
| GAP-006: Tracing | ✅ | 100% | - |
| **GAP-007: Extractors** | ✅ | **Setup** | **+5%** |
| Docker Swarm | ✅ | 100% | +10% |

**Score Geral**: **94%** (target 95%)

---

**Última atualização**: 2026-02-13  
**Próximo GAP recomendado**: GAP-005 (ClickHouse OLAP) → 94% → 96%
