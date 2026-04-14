# Scripts de Monitoramento

Esta pasta contém scripts para monitoramento em tempo real de Kafka e MinIO.

## Arquivos

### monitor_kafka_realtime.py
Monitora mensagens do Kafka em tempo real, mostrando:
- Novas mensagens conforme chegam
- Histórico de mensagens
- Estatísticas do topic

**Uso:**
```bash
python monitor_kafka_realtime.py
```

### monitor_minio_realtime.py
Monitora alterações nos buckets do MinIO em tempo real:
- Novos arquivos criados
- Tamanho dos arquivos
- Estrutura de pastas

**Uso:**
```bash
python monitor_minio_realtime.py
```

### check_kafka_data.py
Verifica dados no Kafka:
- Quantidade de mensagens
- Últimas mensagens
- Status do topic

**Uso:**
```bash
python check_kafka_data.py
```

### check_minio_files.py
Lista arquivos nos buckets do MinIO:
- Bronze, Silver, Gold
- Quantidade e tamanho
- Estrutura hierárquica

**Uso:**
```bash
python check_minio_files.py
```

### check_data_destination.py
Mostra para onde vão os dados:
- Fluxo batch vs streaming
- Destinos de cada pipeline
- Diagrama visual

**Uso:**
```bash
python check_data_destination.py
```

### check_unified_structure.py
Verifica estrutura unificada:
- Separação batch/ e streaming/
- Validação da arquitetura Lambda
- Consistência dos buckets

**Uso:**
```bash
python check_unified_structure.py
```

## Propósito

Estes scripts são essenciais para:
- ✅ Validar que os pipelines estão funcionando
- ✅ Monitorar dados em tempo real
- ✅ Troubleshooting rápido  
- ✅ Demonstrações para a banca

## Navegação

- [Voltar para raiz](../../README.md)
- [Scripts de teste](../testing/README.md)
- [Scripts de análise](../analysis/README.md)
