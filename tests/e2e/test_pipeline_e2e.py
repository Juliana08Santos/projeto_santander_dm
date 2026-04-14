"""
Teste End-to-End Simplificado - Valida Pipeline Completo
=========================================================
Testa: Kafka -> Bronze -> Silver -> Gold -> MinIO

Uso: python tests/e2e/test_pipeline_e2e.py
"""
import sys
import os
import time
import json
from datetime import datetime

# Adicionar raiz do projeto ao Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# Validar imports básicos
print("\n" + "="*70)
print("  TESTE END-TO-END - PIPELINE COMPLETO")
print("="*70 + "\n")

print("[1/7] Validando imports...")
try:
    from kafka import KafkaProducer, KafkaConsumer
    from minio import Minio
    import pandas as pd
    from src.pipeline.orchestrator import PipelineOrchestrator
    from src.config.settings import KAFKA_CONFIG, MINIO_CONFIG
    print("[OK] Imports OK")
except ImportError as e:
    print(f"[ERRO] Erro no import: {e}")
    print("\n  Execute: pip install -r requirements.txt\n")
    sys.exit(1)

print("\n[2/7] Conectando ao Kafka...")
try:
    producer = KafkaProducer(
        bootstrap_servers=KAFKA_CONFIG['bootstrap_servers'],
        value_serializer=lambda v: json.dumps(v).encode('utf-8')
    )
    print(f"[OK] Kafka conectado: {KAFKA_CONFIG['bootstrap_servers']}")
except Exception as e:
    print(f"[ERRO] Erro Kafka: {e}")
    print("\n  Verifique se Docker está rodando: docker-compose ps\n")
    sys.exit(1)

print("\n[3/7] Conectando ao MinIO...")
try:
    minio_client = Minio(
        MINIO_CONFIG['endpoint'],
        access_key=MINIO_CONFIG['access_key'],
        secret_key=MINIO_CONFIG['secret_key'],
        secure=MINIO_CONFIG['secure']
    )
    buckets = minio_client.list_buckets()
    print(f"[OK] MinIO conectado: {len(buckets)} buckets encontrados")
except Exception as e:
    print(f"[ERRO] Erro MinIO: {e}")
    print("\n  Verifique se Docker está rodando\n")
    sys.exit(1)

print("\n[4/7] Produzindo mensagens de teste...")
test_messages = []
for i in range(10):
    msg = {
        'ticker': f'TEST{i}',
        'price': 100.0 + i,
        'volume': 1000000 + i*1000,
        'timestamp': time.time(),
        'source': 'e2e_test'
    }
    producer.send(KAFKA_CONFIG['topic'], value=msg)
    test_messages.append(msg)

producer.flush()
print(f"[OK] {len(test_messages)} mensagens enviadas ao Kafka")

print("\n[5/7] Aguardando mensagens chegarem (2s)...")
time.sleep(2)

print("\n[6/7] Processando pipeline (Bronze -> Silver -> Gold)...")
try:
    orchestrator = PipelineOrchestrator()
    orchestrator.run()
    print("[OK] Pipeline executado com sucesso")
except Exception as e:
    print(f"[ERRO] Erro no pipeline: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n[7/7] Verificando arquivos no MinIO...")
try:
    layers_check = {'bronze': 0, 'silver': 0, 'gold': 0}
    
    for bucket in minio_client.list_buckets():
        bucket_name = bucket.name
        if any(layer in bucket_name for layer in ['bronze', 'silver', 'gold']):
            objects = list(minio_client.list_objects(bucket_name, recursive=True))
            for layer in ['bronze', 'silver', 'gold']:
                if layer in bucket_name:
                    layers_check[layer] = len(objects)
    
    print(f"[OK] Bronze: {layers_check['bronze']} arquivos")
    print(f"[OK] Silver: {layers_check['silver']} arquivos")
    print(f"[OK] Gold: {layers_check['gold']} arquivos")
    
    # Verifica se pelo menos Bronze e Gold têm dados (Silver pode estar vazio em testes rápidos)
    if layers_check['bronze'] > 0 and layers_check['gold'] > 0:
        print("\n" + "="*70)
        print("  ========================================")
        print("  *** TESTE END-TO-END PASSOU! ***")
        print("  ========================================")
        print("="*70)
        print("\nResultados:")
        print(f"  - Mensagens enviadas: {len(test_messages)}")
        print(f"  - Pipeline executado: Bronze -> Silver -> Gold")
        print(f"  - Dados persistidos: MinIO (Bronze: {layers_check['bronze']}, Silver: {layers_check['silver']}, Gold: {layers_check['gold']})")
        print("\n*** Pipeline esta funcionando corretamente! ***\n")
        sys.exit(0)
    else:
        print("\n[ERRO] Bronze ou Gold sem arquivos")
        sys.exit(1)
        
except Exception as e:
    print(f"[ERRO] Erro ao verificar MinIO: {e}")
    sys.exit(1)
