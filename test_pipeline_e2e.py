"""
Pipeline End-to-End: Kafka → Bronze → Silver → Gold
"""
import json
import time
from datetime import datetime
from kafka import KafkaConsumer
from minio import Minio
import pandas as pd
from io import BytesIO

print("\n========================================")
print("  PASSO 6/6: Pipeline Bronze→Silver→Gold")
print("========================================\n")

# Conectar serviços
minio_client = Minio(
    "localhost:9000",
    access_key="minioadmin",
    secret_key="minioadmin",
    secure=False
)

consumer = KafkaConsumer(
    'stock-prices',
    bootstrap_servers=['localhost:9092'],
    value_deserializer=lambda m: json.loads(m.decode('utf-8')),
    auto_offset_reset='latest',
    consumer_timeout_ms=10000,
    group_id='test-pipeline-e2e'
)

print("✅ Conectado ao Kafka e MinIO\n")

# BRONZE: Consumir mensagens do Kafka
print("📥 BRONZE - Consumindo do Kafka...")
messages = []
start_time = time.time()

for message in consumer:
    messages.append(message.value)
    if len(messages) >= 5 or (time.time() - start_time) > 10:
        break

print(f"   Coletadas: {len(messages)} mensagens")

if len(messages) == 0:
    print("\n⚠️  Nenhuma mensagem nova no Kafka")
    print("   Produzindo mensagens de teste...")
    
    # Produzir mensagens de teste
    from kafka import KafkaProducer
    producer = KafkaProducer(
        bootstrap_servers=['localhost:9092'],
        value_serializer=lambda v: json.dumps(v).encode('utf-8')
    )
    
    for i in range(5):
        msg = {
            "ticker": f"TEST{i}",
            "timestamp": datetime.now().isoformat(),
            "price": 100.0 + i,
            "volume": 1000 * (i + 1)
        }
        producer.send('stock-prices', value=msg)
        messages.append(msg)
    
    producer.flush()
    producer.close()
    print(f"   Produzidas: {len(messages)} mensagens")

# Salvar no MinIO Bronze
bronze_data = json.dumps(messages).encode('utf-8')
bronze_key = f"bronze_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

minio_client.put_object(
    'bronze',
    bronze_key,
    BytesIO(bronze_data),
    len(bronze_data),
    content_type='application/json'
)

print(f"   ✅ Salvo no MinIO Bronze: {bronze_key}")

# SILVER: Limpar e transformar
print("\n🔄 SILVER - Limpeza e transformação...")
df = pd.DataFrame(messages)

# Validações
df = df.dropna()  # Remover nulos
df['price'] = pd.to_numeric(df['price'], errors='coerce')
df['volume'] = pd.to_numeric(df['volume'], errors='coerce')
df = df[df['price'] > 0]  # Preços válidos

print(f"   Registros limpos: {len(df)}")

# Salvar no MinIO Silver
silver_buffer = BytesIO()
df.to_parquet(silver_buffer, index=False)
silver_buffer.seek(0)
silver_key = f"silver_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.parquet"

minio_client.put_object(
    'silver',
    silver_key,
    silver_buffer,
    silver_buffer.getbuffer().nbytes,
    content_type='application/octet-stream'
)

print(f"   ✅ Salvo no MinIO Silver: {silver_key}")

# GOLD: Métricas agregadas
print("\n📊 GOLD - Métricas agregadas...")

metrics = {
    'total_records': len(df),
    'avg_price': float(df['price'].mean()) if len(df) > 0 else 0,
    'max_price': float(df['price'].max()) if len(df) > 0 else 0,
    'min_price': float(df['price'].min()) if len(df) > 0 else 0,
    'total_volume': int(df['volume'].sum()) if len(df) > 0 else 0,
    'timestamp': datetime.now().isoformat()
}

print(f"   Registros: {metrics['total_records']}")
print(f"   Preço médio: R$ {metrics['avg_price']:.2f}")
print(f"   Volume total: {metrics['total_volume']:,}")

# Salvar no MinIO Gold
gold_data = json.dumps(metrics).encode('utf-8')
gold_key = f"gold_metrics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

minio_client.put_object(
    'gold',
    gold_key,
    BytesIO(gold_data),
    len(gold_data),
    content_type='application/json'
)

print(f"   ✅ Salvo no MinIO Gold: {gold_key}")

print("\n✅ SUCESSO: Pipeline completo executado!")
print(f"\n📈 Fluxo: Kafka → Bronze → Silver → Gold")
print(f"   Bronze: {bronze_key}")
print(f"   Silver: {silver_key}")
print(f"   Gold:   {gold_key}")

print("\n========================================\n")
