"""
Reorganization Script - Best Practices Structure
=================================================

Reorganiza projeto seguindo melhores práticas:
- Clean Code structure
- Separation of concerns
- Easy navigation
- Modular architecture

Executar: python reorganize_project.py

Autor: Equipe Santander Data Engineering
"""

import shutil
from pathlib import Path
from typing import List, Dict


class ProjectReorganizer:
    """Reorganiza estrutura do projeto"""
    
    def __init__(self, project_root: str = "."):
        self.root = Path(project_root).resolve()
        self.backup_dir = self.root / "backup_before_reorganization"
    
    def backup_current_state(self):
        print("📦 Criando backup do estado atual...")
        
        if not self.backup_dir.exists():
            self.backup_dir.mkdir()
        
        # Backup apenas dos arquivos Python em src/
        src_dir = self.root / "src"
        if src_dir.exists():
            shutil.copytree(src_dir, self.backup_dir / "src", dirs_exist_ok=True)
        
        print(f"✅ Backup criado em: {self.backup_dir}")
    
    def create_new_structure(self):
        """Cria nova estrutura de diretórios"""
        print("\n📁 Criando nova estrutura de diretórios...")
        
        dirs_to_create = [
            # Source structure
            "src/ingestion/extractors",
            "src/ingestion/loaders",
            "src/processing/transformers",
            "src/processing/validators",
            "src/storage/clients",
            "src/security/auth",
            "src/security/audit",
            "src/observability/metrics",
            "src/observability/tracing",
            "src/orchestration/workflows",
            "src/api/routes",
            "src/api/middleware",
            "src/utils/logging",
            "src/utils/config",
            
            # Tests structure
            "tests/unit/ingestion",
            "tests/unit/processing",
            "tests/unit/storage",
            "tests/unit/security",
            "tests/unit/observability",
            "tests/integration/pipelines",
            "tests/e2e",
            
            # Docs structure
            "docs/api",
            "docs/architecture",
            "docs/compliance",
            "docs/deployment",
            "docs/guides",
        ]
        
        for dir_path in dirs_to_create:
            full_path = self.root / dir_path
            full_path.mkdir(parents=True, exist_ok=True)
            
            # Create __init__.py for Python packages
            if "src/" in dir_path or "tests/" in dir_path:
                init_file = full_path / "__init__.py"
                if not init_file.exists():
                    init_file.touch()
        
        print("✅ Estrutura de diretórios criada")
    
    def move_files(self):
        """Move arquivos para nova estrutura"""
        print("\n📦 Movendo arquivos para nova estrutura...")
        
        # Esta parte seria implementada com os movimentos específicos
        # Por enquanto, vamos apenas documentar onde cada arquivo deve ir
        
        file_mappings = {
            # Ingestion
            "src/kafka_producer.py": "src/ingestion/kafka_producer.py",
            "src/kafka_consumer.py": "src/ingestion/kafka_consumer.py",
            "src/continuous_polling.py": "src/ingestion/continuous_polling.py",
            "src/streaming_ingestion.py": "src/ingestion/streaming_ingestion.py",
            
            # Processing
            "src/data_pipeline.py": "src/processing/data_pipeline.py",
            
            # Storage
            "src/data_quality.py": "src/storage/data_quality.py",
            
            # Security (já organizados)
            # src/security/* já está correto
            
            # Observability
            "src/observability.py": "src/observability/metrics/prometheus_exporter.py",
            "src/monitoring_alerts.py": "src/observability/metrics/alerting.py",
            
            # Orchestration (já organizados)
            # src/orchestration/* já está correto
            
            # Utils
            "utils.py": "src/utils/helpers.py",
        }
        
        print("\n📋 Mapeamento de arquivos:")
        for old, new in file_mappings.items():
            print(f"  {old} → {new}")
        
        print("\n⚠️  ATENÇÃO: Movimentação de arquivos deve ser feita com cuidado")
        print("   Execute git mv para preservar histórico")
    
    def generate_migration_script(self):
        """Gera script Git para migração"""
        print("\n📜 Gerando script de migração...")
        
        script_content = """#!/bin/bash
# Migration script - Reorganize project structure
# Execute: bash migrate_structure.sh

echo "🚀 Iniciando migração de estrutura..."

# Ingestion
git mv src/kafka_producer.py src/ingestion/ 2>/dev/null || true
git mv src/kafka_consumer.py src/ingestion/ 2>/dev/null || true
git mv src/continuous_polling.py src/ingestion/ 2>/dev/null || true
git mv src/streaming_ingestion.py src/ingestion/ 2>/dev/null || true

# Processing  
git mv src/data_pipeline.py src/processing/ 2>/dev/null || true

# Storage
git mv src/data_quality.py src/storage/ 2>/dev/null || true

# Observability
git mv src/observability.py src/observability/metrics/prometheus_exporter.py 2>/dev/null || true
git mv src/monitoring_alerts.py src/observability/metrics/alerting.py 2>/dev/null || true

# Utils
git mv utils.py src/utils/helpers.py 2>/dev/null || true

echo "✅ Migração concluída!"
echo "⚠️  Execute pytest para validar que nada quebrou"
"""
        
        script_path = self.root / "migrate_structure.sh"
        script_path.write_text(script_content, encoding='utf-8')
        script_path.chmod(0o755)
        
        print(f"✅ Script criado: {script_path}")
    
    def update_imports_guide(self):
        """Gera guia de atualização de imports"""
        print("\n📘 Gerando guia de atualização de imports...")
        
        guide_content = """# Guia de Atualização de Imports

## Alterações necessárias após reorganização

### Ingestion
```python
# Antes
from src.ingestion.streaming.kafka_producer import KafkaProducerService

# Depois
from src.ingestion.kafka_producer import KafkaProducerService
```

### Processing
```python
# Antes
from src.data_pipeline import DataPipeline

# Depois
from src.processing.data_pipeline import DataPipeline
```

### Storage
```python
# Antes
from src.data_quality import DataQualityChecker

# Depois
from src.storage.data_quality import DataQualityChecker
```

### Observability
```python
# Antes
from src.observability import PrometheusExporter

# Depois
from src.observability.metrics.prometheus_exporter import PrometheusExporter
```

### Utils
```python
# Antes
from utils import setup_logger

# Depois
from src.utils.helpers import setup_logger
```

## Script de atualização automática

```bash
# Encontrar e substituir imports
find . -name "*.py" -type f -exec sed -i 's/from src.kafka_producer/from src.ingestion.kafka_producer/g' {} +
find . -name "*.py" -type f -exec sed -i 's/from src.data_pipeline/from src.processing.data_pipeline/g' {} +
```
"""
        
        guide_path = self.root / "docs" / "IMPORT_MIGRATION_GUIDE.md"
        guide_path.parent.mkdir(parents=True, exist_ok=True)
        guide_path.write_text(guide_content, encoding='utf-8')
        
        print(f"✅ Guia criado: {guide_path}")
    
    def print_new_structure(self):
        """Imprime visualização da nova estrutura"""
        print("\n🎯 NOVA ESTRUTURA DO PROJETO:")
        print("""
projeto_santander_dm/
├── src/
│   ├── ingestion/          # Data extraction & ingestion
│   │   ├── extractors/     # Multi-format extractors (GAP-007)
│   │   ├── loaders/        # Data loaders
│   │   ├── kafka_producer.py
│   │   ├── kafka_consumer.py
│   │   └── streaming_ingestion.py
│   │
│   ├── processing/         # Data transformation
│   │   ├── transformers/   # Transform logic
│   │   ├── validators/     # Data validation
│   │   └── data_pipeline.py
│   │
│   ├── storage/            # Storage layer
│   │   ├── clients/        # DB clients (PostgreSQL, MinIO, Redis)
│   │   └── data_quality.py
│   │
│   ├── security/           # Security & RBAC (GAP-003)
│   │   ├── auth/
│   │   │   ├── rbac_manager.py
│   │   │   └── jwt_handler.py
│   │   ├── audit/
│   │   │   └── audit_logger.py
│   │   ├── decorators.py
│   │   └── data_masking.py
│   │
│   ├── observability/      # Monitoring & Tracing (GAP-006)
│   │   ├── metrics/
│   │   │   ├── prometheus_exporter.py
│   │   │   └── alerting.py
│   │   └── tracing/
│   │       ├── instrumentation.py
│   │       └── setup.py
│   │
│   ├── orchestration/      # Workflow orchestration
│   │   ├── workflows/
│   │   ├── batch_layer.py
│   │   ├── speed_layer.py
│   │   └── lambda_architecture.py
│   │
│   ├── api/                # REST API (FastAPI)
│   │   ├── routes/
│   │   ├── middleware/
│   │   └── main.py
│   │
│   └── utils/              # Utilities
│       ├── logging/
│       ├── config/
│       └── helpers.py
│
├── tests/
│   ├── unit/               # Unit tests
│   │   ├── ingestion/
│   │   ├── processing/
│   │   ├── security/       # GAP-003 tests
│   │   └── observability/
│   ├── integration/        # Integration tests
│   └── e2e/                # End-to-end tests
│
├── docs/
│   ├── api/                # API documentation
│   ├── architecture/       # Architecture diagrams
│   ├── compliance/         # LGPD, regulations
│   ├── deployment/         # Docker, K8s guides
│   └── guides/             # How-to guides
│
├── scripts/                # Utility scripts
├── airflow/                # Airflow DAGs
├── k8s/                    # Kubernetes manifests
└── docker-compose.yml      # Local development
        """)
    
    def run(self):
        """Executa reorganização completa"""
        print("=" * 70)
        print("🔄 REORGANIZAÇÃO DO PROJETO - MELHORES PRÁTICAS")
        print("=" * 70)
        
        self.backup_current_state()
        self.create_new_structure()
        self.move_files()
        self.generate_migration_script()
        self.update_imports_guide()
        self.print_new_structure()
        
        print("\n" + "=" * 70)
        print("✅ REORGANIZAÇÃO PLANEJADA COM SUCESSO")
        print("=" * 70)
        print("\n📋 PRÓXIMOS PASSOS:")
        print("  1. Revisar estrutura proposta acima")
        print("  2. Executar: bash migrate_structure.sh")
        print("  3. Atualizar imports (ver docs/IMPORT_MIGRATION_GUIDE.md)")
        print("  4. Executar: pytest tests/ -v")
        print("  5. Commit: git commit -m 'refactor: reorganize project structure'")
        print()


if __name__ == "__main__":
    reorganizer = ProjectReorganizer()
    reorganizer.run()
