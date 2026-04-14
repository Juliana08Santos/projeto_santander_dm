# Scripts de Teste

Esta pasta contém scripts para testar pipelines batch e streaming.

## Arquivos

### test_batch_e_streaming_completo.py
**Teste completo end-to-end** do projeto:
- Mostra estado inicial (Bronze, Silver, Gold)
- Dispara DAG batch (batch_etl_historical)
- Dispara DAG streaming (streaming_producer_automatic)
- Consome Kafka e salva no MinIO
- Mostra estado final e comparação
- Abre MinIO Console e Airflow UI

**Duração**: ~95 segundos (1min 30s)

**Uso:**
```bash
python test_batch_e_streaming_completo.py
```

**Saída esperada:**
- Tabela comparativa (ANTES → DEPOIS)
- Amostras de dados de cada camada
- Diagrama visual de fluxo de dados
- Novos arquivos em Bronze/batch/, Bronze/streaming/, Silver/, Gold/

## Propósito

Estes scripts são usados para:
- ✅ **Validação completa**: Testar pipelines batch + streaming juntos
- ✅ **Demonstração**: Mostrar arquitetura Lambda funcionando
- ✅ **Troubleshooting**: Identificar onde dados param de fluir
- ✅ **Banca**: Executar demonstração ao vivo

## Como Executar

### Método 1 - Script PowerShell (Recomendado)
```powershell
cd ../../scripts/setup
.\\EXECUTAR_TESTE.ps1
```

### Método 2 - Diretamente
```bash
python test_batch_e_streaming_completo.py
```

### Método 3 - Arquivo Batch
```cmd
cd ../../scripts/setup
EXECUTAR_TESTE_COMPLETO.bat
```

## Resultados

Após executar, você verá:

```
┌─────────────────────────────┬─────────┬─────────┬───────────┐
│ Localização                 │  Antes  │  Depois │ Diferença │
├─────────────────────────────┼─────────┼─────────┼───────────┤
│ Bronze/Batch                │    9    │   14    │    +5     │
│ Bronze/Streaming            │    3    │    8    │    +5     │
│ Silver/Batch                │    9    │   14    │    +5     │
│ Silver/Streaming            │    3    │    8    │    +5     │
│ Gold                        │    1    │    2    │    +1     │
└─────────────────────────────┴─────────┴─────────┴───────────┘
```

## Navegação

- [Voltar para raiz](../../README.md)
- [Scripts de monitoramento](../monitoring/README.md)
- [Scripts de setup](../setup/README.md)
