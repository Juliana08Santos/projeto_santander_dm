# Instalação Rápida - Novas Dependências

## Instalar todas de uma vez

```bash
pip install -r requirements.txt
```

## Ou instalar apenas as novas (GAP-003 + GAP-007)

```bash
# GAP-003: Security & RBAC
pip install fastapi uvicorn flask pyjwt bcrypt cryptography

# GAP-007: Multi-Format Extractors
pip install boto3 pymongo elasticsearch
```

## Verificar instalação

```bash
python -c "import jwt, boto3, pymongo, elasticsearch; print('✅ All dependencies installed')"
```

## Troubleshooting

### Erro: No module named 'fastapi'
```bash
pip install fastapi uvicorn
```

### Erro: No module named 'boto3'
```bash
pip install boto3
```

### Erro: No module named 'pymongo'
```bash
pip install pymongo
```

### Erro: Cannot import name 'Elasticsearch'
```bash
pip install elasticsearch
```

### Erro: ModuleNotFoundError: No module named 'src'
```bash
# Adicionar src/ ao PYTHONPATH
export PYTHONPATH="$PWD:$PWD/src"  # Linux/Mac
$env:PYTHONPATH = "$PWD;$PWD\src"  # Windows PowerShell
```

## Versões Usadas

- Python: 3.11+
- fastapi: 0.109.0
- uvicorn: 0.27.0
- flask: 3.0.0
- pyjwt: 2.8.0
- boto3: 1.34.34
- pymongo: 4.6.1
- elasticsearch: 8.12.0
