# Consumidores Kafka

Consumidores Kafka para processamento de dados streaming.

## Arquivos

### kafka_to_minio_consumer.py
**Consumidor principal** que lê mensagens do Kafka e salva no MinIO.

**Funcionalidade:**
- Consome mensagens do topic `stock-prices`
- Salva dados raw na camada Bronze (`santander-bronze/streaming/`)
- Aplica transformações e salva na camada Silver (`santander-silver/streaming/`)
- Feature engineering: daily_return, price_range, avg_price

**Uso:**
```bash
python kafka_to_minio_consumer.py [max_messages] [timeout_seconds]
```

**Exemplos:**
```bash
# Consumir 10 mensagens
python kafka_to_minio_consumer.py 10 30

# Consumir por 60 segundos
python kafka_to_minio_consumer.py 999 60

# Usar padrões (20 mensagens, 15 segundos)
python kafka_to_minio_consumer.py
```

## Arquitetura

```
Kafka (stock-prices topic)
    ↓
kafka_to_minio_consumer.py
    ↓
MinIO Bronze (streaming/dt=YYYY-MM-DD/batch_X.parquet)
    ↓
Transformação (daily_return, price_range, avg_price)
    ↓
MinIO Silver (streaming/dt=YYYY-MM-DD/batch_X.parquet)
```

## Configuração

**Kafka:**
- Bootstrap server: `localhost:9092`
- Topic: `stock-prices`
- Consumer Group: `kafka-to-minio-unified`

**MinIO:**
- Endpoint: `localhost:9000`
- Access Key: `minioadmin`
- Secret Key: `minioadmin`
- Buckets: `santander-bronze`, `santander-silver`

## Integração

Este consumidor é usado por:
- `scripts/testing/test_batch_e_streaming_completo.py`
- `scripts/execution/EXECUTAR_TESTE.ps1`
- Testes automatizados

## Monitoramento

Para ver o consumidor em ação:
```bash
cd ../../scripts/monitoring
python monitor_kafka_realtime.py
```

## Navegação

- [Voltar para raiz](../../README.md)
- [Scripts de monitoramento](../../scripts/monitoring/README.md)
- [Scripts de teste](../../scripts/testing/README.md)
