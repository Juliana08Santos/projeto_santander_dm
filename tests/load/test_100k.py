"""
Teste de Carga Extremo - 100K Mensagens End-to-End
Valida escalabilidade do pipeline completo: Produce → Consume → Process → Store
"""
import time
import json
import random
from datetime import datetime
from colorama import Fore, Style, init
from kafka import KafkaProducer
from src.pipeline.orchestrator import PipelineOrchestrator

init(autoreset=True)

print(f"\n{Fore.CYAN}{'='*70}")
print(f"{Fore.CYAN}  TESTE DE CARGA EXTREMO - 100K MENSAGENS")
print(f"{Fore.CYAN}{'='*70}\n")

# Configuração
NUM_MESSAGES = 100000
BATCH_SIZE = 1000
TICKERS = ['PETR4.SA', 'VALE3.SA', 'ITUB4.SA', 'BBDC4.SA', 'ABEV3.SA',
           'MGLU3.SA', 'B3SA3.SA', 'WEGE3.SA', 'RENT3.SA', 'LREN3.SA',
           'AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA']

print(f"{Fore.YELLOW}[CONFIGURAÇÃO]")
print(f"  Mensagens: {NUM_MESSAGES:,}")
print(f"  Batch size: {BATCH_SIZE}")
print(f"  Tickers: {len(TICKERS)}")
print()

# ============================================
# FASE 1: PRODUÇÃO
# ============================================
print(f"\n{Fore.CYAN}{'─'*70}")
print(f"{Fore.CYAN}[FASE 1/2] PRODUÇÃO - Kafka Producer")
print(f"{Fore.CYAN}{'─'*70}\n")

producer = KafkaProducer(
    bootstrap_servers='localhost:9092',
    value_serializer=lambda v: json.dumps(v).encode('utf-8'),
    compression_type='gzip',
    batch_size=16384,
    linger_ms=10,
    acks=1  # Não espera todas as réplicas (mais rápido)
)

print(f"{Fore.YELLOW}Produzindo {NUM_MESSAGES:,} mensagens...")
stats_production = {
    'start_time': time.time(),
    'messages_sent': 0,
    'batches': 0,
    'errors': 0
}

try:
    for batch_num in range(NUM_MESSAGES // BATCH_SIZE):
        batch_start = time.time()
        
        for i in range(BATCH_SIZE):
            data = {
                'ticker': random.choice(TICKERS),
                'price': round(random.uniform(20, 150), 2),
                'volume': random.randint(1000000, 20000000),
                'timestamp': time.time(),
                'batch': batch_num
            }
            
            producer.send('stock-prices', value=data)
            stats_production['messages_sent'] += 1
        
        producer.flush()
        stats_production['batches'] += 1
        
        batch_duration = time.time() - batch_start
        throughput = BATCH_SIZE / batch_duration
        
        # Progress a cada 10 batches
        if (batch_num + 1) % 10 == 0:
            progress = (stats_production['messages_sent'] / NUM_MESSAGES) * 100
            print(f"\r  {Fore.WHITE}Progresso: {progress:5.1f}% | "
                  f"Enviado: {stats_production['messages_sent']:,} msgs | "
                  f"Throughput: {throughput:,.0f} msg/s", end='', flush=True)
    
    print()  # Nova linha
    
except Exception as e:
    print(f"\n{Fore.RED}[ERRO] Produção falhou: {e}")
    stats_production['errors'] += 1
    
finally:
    producer.close()

stats_production['end_time'] = time.time()
stats_production['duration'] = stats_production['end_time'] - stats_production['start_time']
stats_production['throughput'] = stats_production['messages_sent'] / stats_production['duration']

# Relatório de Produção
print(f"\n{Fore.GREEN}[PRODUÇÃO COMPLETA]")
print(f"  Mensagens: {stats_production['messages_sent']:,}")
print(f"  Duração: {stats_production['duration']:.2f}s")
print(f"  Throughput: {stats_production['throughput']:,.0f} msg/s")
print(f"  Erros: {stats_production['errors']}")

# ============================================
# FASE 2: PROCESSAMENTO
# ============================================
print(f"\n{Fore.CYAN}{'─'*70}")
print(f"{Fore.CYAN}[FASE 2/2] PROCESSAMENTO - Pipeline ETL")
print(f"{Fore.CYAN}{'─'*70}\n")

print(f"{Fore.YELLOW}Aguardando Kafka stabilizar (5s)...")
time.sleep(5)

print(f"{Fore.YELLOW}Iniciando pipeline Bronze -> Silver -> Gold...\n")

orchestrator = PipelineOrchestrator()

stats_processing = {
    'start_time': time.time()
}

try:
    orchestrator.run()
    stats_processing['success'] = True
    
except Exception as e:
    print(f"\n{Fore.RED}[ERRO] Pipeline falhou: {e}")
    stats_processing['success'] = False
    stats_processing['error'] = str(e)

stats_processing['end_time'] = time.time()
stats_processing['duration'] = stats_processing['end_time'] - stats_processing['start_time']

# ============================================
# RELATÓRIO FINAL
# ============================================
print(f"\n{Fore.CYAN}{'='*70}")
print(f"{Fore.CYAN}  RELATÓRIO FINAL - TESTE 100K")
print(f"{Fore.CYAN}{'='*70}\n")

# Métricas Gerais
total_duration = stats_processing['end_time'] - stats_production['start_time']

print(f"{Fore.WHITE}[VISÃO GERAL]")
print(f"  Duração total: {total_duration:.2f}s ({total_duration/60:.1f} min)")
print(f"  Mensagens produzidas: {stats_production['messages_sent']:,}")
print(f"  Status: {Fore.GREEN + '[OK] SUCESSO' if stats_processing['success'] else Fore.RED + '[ERRO] FALHA'}")
print()

# Fase 1 - Produção
print(f"{Fore.YELLOW}[FASE 1 - PRODUÇÃO]")
print(f"  Duração: {stats_production['duration']:.2f}s")
print(f"  Throughput: {stats_production['throughput']:,.0f} msg/s")
print(f"  Batches: {stats_production['batches']}")
print(f"  Erros: {stats_production['errors']}")
print()

# Fase 2 - Processamento
print(f"{Fore.YELLOW}[FASE 2 - PROCESSAMENTO]")
print(f"  Duração: {stats_processing['duration']:.2f}s")
if stats_processing['success']:
    processing_throughput = NUM_MESSAGES / stats_processing['duration']
    print(f"  Throughput: {processing_throughput:.0f} msg/s")
else:
    print(f"  Erro: {stats_processing.get('error', 'Desconhecido')}")
print()

# Análise de Performance
print(f"{Fore.YELLOW}[ANÁLISE DE PERFORMANCE]")
if stats_processing['success']:
    production_pct = (stats_production['duration'] / total_duration) * 100
    processing_pct = (stats_processing['duration'] / total_duration) * 100
    
    print(f"  Produção: {production_pct:.1f}% do tempo total")
    print(f"  Processamento: {processing_pct:.1f}% do tempo total")
    print()
    
    # Identificar bottleneck
    if production_pct > processing_pct:
        print(f"  {Fore.RED}⚠ Bottleneck: PRODUÇÃO (Kafka Producer)")
        print(f"    -> Sugestao: Aumentar batch_size ou paralelizar")
    else:
        print(f"  {Fore.RED}⚠ Bottleneck: PROCESSAMENTO (Pipeline ETL)")
        print(f"    -> Sugestao: Aumentar particoes Kafka ou usar Spark")
    print()

# Estimativas de Escala
print(f"{Fore.YELLOW}[ESTIMATIVAS DE ESCALA]")
if stats_processing['success']:
    # Calcular quanto tempo levaria para 1M de mensagens
    time_for_1m = (total_duration / NUM_MESSAGES) * 1000000
    print(f"  1 Milhão de mensagens: ~{time_for_1m/60:.1f} min")
    
    # Calcular quanto processaria em 1 hora
    msgs_per_hour = NUM_MESSAGES / (total_duration / 3600)
    print(f"  Capacidade/hora: {msgs_per_hour:,.0f} mensagens")
    
    # Calcular quanto processaria em 1 dia
    msgs_per_day = msgs_per_hour * 24
    print(f"  Capacidade/dia: {msgs_per_day:,.0f} mensagens")
print()

# Recursos utilizados
print(f"{Fore.YELLOW}[RECURSOS]")
print(f"  Kafka Partitions: 10")
print(f"  Consumers: 1 (single-threaded)")
print(f"  Processing: Pandas (in-memory)")
print(f"  Storage: MinIO (local)")
print()

# Recomendações
print(f"{Fore.GREEN}[RECOMENDAÇÕES PARA ESCALAR]")
print(f"  1. Consumer Group: 10 consumers (1 por partição)")
print(f"  2. Spark: Processar distributed ao invés de Pandas")
print(f"  3. Batch processing: 5000+ msgs/vez ao invés de streaming")
print(f"  4. Kafka cluster: 3 brokers com replicação")
print(f"  5. MinIO cluster: Distributed mode (4+ nodes)")
print()

# Próximos passos
print(f"{Fore.CYAN}[PRÓXIMOS PASSOS]")
print(f"  • Visualizar dados no Grafana: http://localhost:3000")
print(f"  • Consultar métricas no Prometheus: http://localhost:9090")
print(f"  • Explorar dados no MinIO: http://localhost:9001")
print(f"  • Revisar logs estruturados para detalhes")
print()

print(f"{Fore.CYAN}{'='*70}\n")

# Salvar relatório em arquivo
report_filename = f"relatorio_100k_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
with open(report_filename, 'w', encoding='utf-8') as f:
    f.write(f"RELATÓRIO - TESTE 100K MENSAGENS\n")
    f.write(f"{'='*70}\n\n")
    f.write(f"Data: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    f.write(f"Mensagens: {NUM_MESSAGES:,}\n")
    f.write(f"Duração total: {total_duration:.2f}s\n\n")
    f.write(f"PRODUÇÃO:\n")
    f.write(f"  - Throughput: {stats_production['throughput']:,.0f} msg/s\n")
    f.write(f"  - Duração: {stats_production['duration']:.2f}s\n\n")
    f.write(f"PROCESSAMENTO:\n")
    f.write(f"  - Status: {'SUCESSO' if stats_processing['success'] else 'FALHA'}\n")
    f.write(f"  - Duração: {stats_processing['duration']:.2f}s\n")

print(f"{Fore.GREEN}[OK] Relatorio salvo: {report_filename}\n")
