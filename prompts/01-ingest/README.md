# Fase 01: Ingestão de Dados

## Objetivo
Garantir extração confiável de dados de múltiplas fontes com 99%+ de sucesso.

## Prompts desta Fase

1. **[prompt_01_yahoo_finance.md](prompt_01_yahoo_finance.md)** - Extração robusta Yahoo Finance
2. **[prompt_02_bcb_api.md](prompt_02_bcb_api.md)** - Integração com Banco Central
3. **[prompt_03_kafka_producer.md](prompt_03_kafka_producer.md)** - Producer Kafka com retry
4. **[prompt_04_error_handling.md](prompt_04_error_handling.md)** - Error handling robusto
5. **[prompt_05_monitoring.md](prompt_05_monitoring.md)** - Métricas de ingestão

## Checklist de Qualidade

- [ ] Taxa de sucesso da API Yahoo Finance: 99%+
- [ ] Retry automático com exponential backoff implementado
- [ ] Validação de schema com Pydantic em todas as fontes
- [ ] Circuit breaker para APIs externas
- [ ] Métricas exportadas para Prometheus
- [ ] Logs estruturados com níveis apropriados
- [ ] Testes de integração com 95%+ cobertura
- [ ] Documentação de todas as APIs utilizadas

## Métricas de Acurácia

| Métrica | Atual | Meta |
|---------|-------|------|
| API Success Rate | 98% | 99.5% |
| Schema Validation | 97% | 100% |
| Data Freshness | <5 min | <3 min |
| Error Rate | 2% | <0.5% |

## Arquivo de Implementação

- `src/ingestion/extractors/api_extractor.py`
- `src/ingestion/streaming/kafka_producer.py`
- `tests/integration/test_extractors.py`
