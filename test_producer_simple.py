"""Script simples para testar producer Kafka"""
import sys
import io
# Força UTF-8 no terminal Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import json
from datetime import datetime
from kafka import KafkaProducer
import time

print("\n========================================")
print("  Testando Producer Kafka")
print("========================================\n")

try:
    # Criar producer
    producer = KafkaProducer(
        bootstrap_servers=['localhost:9092'],
        value_serializer=lambda v: json.dumps(v).encode('utf-8'),
        request_timeout_ms=10000
    )
    print("[OK] Producer conectado ao Kafka (localhost:9092)")
    
    # Enviar 10 mensagens de teste
    topic = 'stock-prices'
    total_sent = 0
    
    for i in range(10):
        message = {
            "ticker": f"TEST{i}",
            "timestamp": datetime.now().isoformat(),
            "price": 100.0 + i,
            "volume": 1000 * (i + 1),
            "test": True
        }
        
        future = producer.send(topic, value=message)
        result = future.get(timeout=10)
        total_sent += 1
        
        print(f"  [{i+1}/10] Mensagem enviada → Partition: {result.partition}, Offset: {result.offset}")
        time.sleep(0.1)
    
    producer.flush()
    producer.close()
    
    print(f"\n[OK] SUCESSO: {total_sent} mensagens enviadas ao topico '{topic}'")
    print("\n========================================\n")
    
except Exception as e:
    print(f"\n[ERRO] FALHA: {e}")
    print("========================================\n")
    exit(1)
