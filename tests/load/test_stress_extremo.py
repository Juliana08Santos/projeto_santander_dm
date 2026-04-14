"""
🔥 TESTE DE STRESS EXTREMO - Simulação de Alta Carga
====================================================
Simula cenários de alta carga para demonstrar escalabilidade do pipeline
"""
import time
import json
import threading
import multiprocessing as mp
from datetime import datetime
from typing import List
import random
from colorama import init, Fore, Style
from kafka import KafkaProducer
import sys
import os

sys.path.insert(0, os.path.abspath('.'))
os.environ['PYTHONPATH'] = os.path.abspath('.')

init()

# ============================================================================
# GERADOR DE DADOS SINTÉTICOS DE ALTA PERFORMANCE
# ============================================================================

TICKERS = [
    # Brasil
    'PETR4.SA', 'VALE3.SA', 'ITUB4.SA', 'BBDC4.SA', 'ABEV3.SA',
    'BBAS3.SA', 'WEGE3.SA', 'B3SA3.SA', 'RENT3.SA', 'SUZB3.SA',
    'RAIL3.SA', 'MGLU3.SA', 'LREN3.SA', 'ECOR3.SA', 'CIEL3.SA',
    # EUA
    'AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA', 'META', 'NVDA',
    'JPM', 'V', 'JNJ', 'WMT', 'UNH', 'MA', 'HD', 'PG',
    # Europa
    'SAP', 'SIE.DE', 'VOW3.DE', 'AIR.PA', 'SAN.MC',
    # Ásia
    'TSM', 'BABA', 'TCEHY', '005930.KS', '2330.TW'
]

def gerar_mensagem_sintetica():
    """Gera mensagem sintética de cotação (muito rápido)"""
    ticker = random.choice(TICKERS)
    base_price = random.uniform(10, 500)
    
    return {
        'ticker': ticker,
        'timestamp': datetime.now().isoformat(),
        'price': round(base_price * random.uniform(0.98, 1.02), 2),
        'open': round(base_price * random.uniform(0.97, 1.03), 2),
        'high': round(base_price * random.uniform(1.00, 1.05), 2),
        'low': round(base_price * random.uniform(0.95, 1.00), 2),
        'volume': random.randint(100000, 10000000),
        'source': 'synthetic_stress_test'
    }

# ============================================================================
# PRODUTOR DE ALTA PERFORMANCE
# ============================================================================

def produtor_worker(worker_id: int, num_mensagens: int, resultados: mp.Queue):
    """Worker que produz mensagens em paralelo"""
    try:
        producer = KafkaProducer(
            bootstrap_servers='localhost:9092',
            value_serializer=lambda v: json.dumps(v).encode('utf-8'),
            compression_type='gzip',
            batch_size=16384,  # 16KB batch
            linger_ms=10,       # Aguarda 10ms para formar batch
            acks=1              # Não espera todos os brokers (mais rápido)
        )
        
        inicio = time.time()
        enviadas = 0
        
        for _ in range(num_mensagens):
            msg = gerar_mensagem_sintetica()
            producer.send('stock-prices', msg)
            enviadas += 1
        
        producer.flush()
        tempo = time.time() - inicio
        
        resultados.put({
            'worker_id': worker_id,
            'enviadas': enviadas,
            'tempo': tempo,
            'throughput': enviadas / tempo if tempo > 0 else 0
        })
        
        producer.close()
        
    except Exception as e:
        resultados.put({
            'worker_id': worker_id,
            'erro': str(e)
        })

# ============================================================================
# TESTES DE STRESS
# ============================================================================

def teste_1k_mensagens():
    """Teste: 1.000 mensagens (baseline)"""
    return 1000, 1, "Baseline (1k msgs, 1 produtor)"

def teste_10k_mensagens():
    """Teste: 10.000 mensagens (carga moderada)"""
    return 10000, 1, "Carga Moderada (10k msgs, 1 produtor)"

def teste_100k_mensagens():
    """Teste: 100.000 mensagens (carga alta)"""
    return 100000, 4, "Carga Alta (100k msgs, 4 produtores)"

def teste_500k_mensagens():
    """Teste: 500.000 mensagens (stress extremo)"""
    return 500000, 8, "Stress Extremo (500k msgs, 8 produtores)"

def teste_1m_mensagens():
    """Teste: 1.000.000 mensagens (stress máximo)"""
    return 1000000, 10, "Stress Máximo (1M msgs, 10 produtores)"

# ============================================================================
# EXECUTOR DO TESTE
# ============================================================================

def executar_teste_stress(total_mensagens: int, num_workers: int, label: str):
    """
    Executa teste de stress com múltiplos produtores paralelos
    """
    print(f"\n{Fore.RED}{'='*80}{Style.RESET_ALL}")
    print(f"{Fore.RED}{label.upper()}{Style.RESET_ALL}")
    print(f"{Fore.RED}{'='*80}{Style.RESET_ALL}\n")
    
    print(f"[CONFIG] Configuracao do Stress Test:")
    print(f"   - Total de mensagens: {total_mensagens:,}")
    print(f"   - Produtores paralelos: {num_workers}")
    print(f"   - Mensagens por produtor: {total_mensagens // num_workers:,}")
    print(f"   - Tickers disponiveis: {len(TICKERS)}")
    print(f"   - Fonte: Dados sinteticos de alta performance\n")
    
    # ========================================================================
    # FASE 1: PRODUÇÃO EM MASSA
    # ========================================================================
    
    print(f"{Fore.CYAN}FASE 1: Produção em Massa{Style.RESET_ALL}\n")
    
    mensagens_por_worker = total_mensagens // num_workers
    resultados_queue = mp.Queue()
    
    # Criar workers
    workers = []
    inicio_total = time.time()
    
    print(f"  [INICIO] Iniciando {num_workers} produtores paralelos...\n")
    
    for i in range(num_workers):
        p = mp.Process(
            target=produtor_worker,
            args=(i, mensagens_por_worker, resultados_queue)
        )
        p.start()
        workers.append(p)
    
    # Aguardar conclusão
    for p in workers:
        p.join()
    
    tempo_total_producao = time.time() - inicio_total
    
    # Coletar resultados
    resultados = []
    while not resultados_queue.empty():
        resultados.append(resultados_queue.get())
    
    # Calcular estatísticas
    total_enviadas = sum(r.get('enviadas', 0) for r in resultados)
    erros = [r for r in resultados if 'erro' in r]
    
    print(f"\n{Fore.CYAN}[RESUMO] Resumo da Producao:{Style.RESET_ALL}")
    print(f"   - Mensagens enviadas: {total_enviadas:,}")
    print(f"   - Tempo total: {tempo_total_producao:.2f}s")
    print(f"   - Throughput: {Fore.GREEN}{total_enviadas/tempo_total_producao:,.0f} msg/s{Style.RESET_ALL}")
    print(f"   - Erros: {len(erros)}\n")
    
    if resultados:
        print(f"  Detalhes por Worker:")
        for r in sorted(resultados, key=lambda x: x.get('worker_id', 0)):
            if 'erro' not in r:
                print(f"     Worker {r['worker_id']}: {r['enviadas']:,} msgs em {r['tempo']:.2f}s ({r['throughput']:,.0f} msg/s)")
    
    # ========================================================================
    # FASE 2: ESTIMATIVA DO PIPELINE
    # ========================================================================
    
    print(f"\n{Fore.CYAN}FASE 2: Estimativa de Processamento{Style.RESET_ALL}\n")
    
    # Baseado nos testes anteriores: ~15-20 msg/s no Kafka consume
    throughput_kafka_consume = 15  # msg/s (pior caso do teste real)
    throughput_bronze = 1000       # msg/s (processamento rápido)
    throughput_silver = 1000       # msg/s
    throughput_gold = 500          # msg/s (agregações)
    
    tempo_estimado_consume = total_enviadas / throughput_kafka_consume
    tempo_estimado_bronze = total_enviadas / throughput_bronze
    tempo_estimado_silver = total_enviadas / throughput_silver
    tempo_estimado_gold = total_enviadas / throughput_gold
    
    tempo_total_estimado = (tempo_estimado_consume + tempo_estimado_bronze + 
                           tempo_estimado_silver + tempo_estimado_gold)
    
    print(f"  [TEMPO] Tempo estimado para processar {total_enviadas:,} mensagens:")
    print(f"     - Kafka Consume: {tempo_estimado_consume/60:.1f} min (bottleneck)")
    print(f"     - Bronze: {tempo_estimado_bronze:.1f}s")
    print(f"     - Silver: {tempo_estimado_silver:.1f}s")
    print(f"     - Gold: {tempo_estimado_gold:.1f}s")
    print(f"     - {Fore.YELLOW}TOTAL: {tempo_total_estimado/60:.1f} minutos{Style.RESET_ALL}\n")
    
    # ========================================================================
    # FASE 3: RECOMENDAÇÕES DE ESCALABILIDADE
    # ========================================================================
    
    print(f"\n{Fore.YELLOW}FASE 3: Estratégias de Escalabilidade{Style.RESET_ALL}\n")
    
    print(f"  [ESCALABILIDADE] Para processar {total_enviadas:,} msgs em tempo real:")
    print(f"     1. {Fore.GREEN}Kafka Particionamento{Style.RESET_ALL}:")
    print(f"        - Aumentar particoes do topico de 1 para 10+")
    print(f"        - Tempo reduziria de {tempo_estimado_consume/60:.1f}min para ~{tempo_estimado_consume/600:.1f}min")
    print(f"     2. {Fore.GREEN}Consumer Groups{Style.RESET_ALL}:")
    print(f"        - Multiplos consumidores paralelos (1 por particao)")
    print(f"        - Processamento distribuido")
    print(f"     3. {Fore.GREEN}Processamento em Batch{Style.RESET_ALL}:")
    print(f"        - Processar 1000 msgs por vez ao inves de 1 por 1")
    print(f"        - Throughput aumentaria 50-100x")
    print(f"     4. {Fore.GREEN}Infraestrutura Cloud{Style.RESET_ALL}:")
    print(f"        - AWS MSK (Kafka gerenciado) + EMR (Spark)")
    print(f"        - Auto-scaling baseado em carga")
    print(f"        - S3 ao inves de MinIO local\n")
    
    # ========================================================================
    # RELATÓRIO FINAL
    # ========================================================================
    
    print(f"\n{Fore.YELLOW}{'='*80}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}[RELATORIO FINAL] {label}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}{'='*80}{Style.RESET_ALL}\n")
    
    print(f"[RESULTADOS] Resultados Obtidos:")
    print(f"   - Producao: {Fore.GREEN}{total_enviadas/tempo_total_producao:,.0f} msg/s{Style.RESET_ALL}")
    print(f"   - Mensagens no Kafka: {total_enviadas:,}")
    print(f"   - Tempo de producao: {tempo_total_producao:.2f}s")
    print(f"   - Eficiencia: {Fore.GREEN}{(total_enviadas/total_mensagens)*100:.1f}%{Style.RESET_ALL}\n")
    
    print(f"[AVISO] Bottleneck Atual:")
    print(f"   - Kafka Consumer: Limitado a ~15-20 msg/s (single partition + single consumer)")
    print(f"   - Tempo para processar tudo: {Fore.YELLOW}~{tempo_total_estimado/60:.1f} minutos{Style.RESET_ALL}\n")
    
    print(f"[OTIMIZACAO] Com Otimizacoes (10 particoes + 10 consumers + batch):")
    print(f"   - Throughput teorico: {Fore.GREEN}~10,000-50,000 msg/s{Style.RESET_ALL}")
    print(f"   - Tempo para processar: {Fore.GREEN}< 1 minuto{Style.RESET_ALL}\n")
    
    print(f"{Fore.YELLOW}{'='*80}{Style.RESET_ALL}\n")
    
    return {
        'mensagens': total_enviadas,
        'tempo_producao': tempo_total_producao,
        'throughput_producao': total_enviadas/tempo_total_producao,
        'tempo_estimado_total': tempo_total_estimado
    }

# ============================================================================
# MENU PRINCIPAL
# ============================================================================

def main():
    print(f"\n{Fore.RED}{'='*80}{Style.RESET_ALL}")
    print(f"{Fore.RED}[STRESS] TESTE DE STRESS EXTREMO - Alta Escalabilidade{Style.RESET_ALL}")
    print(f"{Fore.RED}{'='*80}{Style.RESET_ALL}\n")
    
    print(f"{Fore.YELLOW}[AVISO] Este teste ira gerar GRANDE VOLUME de mensagens no Kafka!{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}   Certifique-se de que o Kafka esta rodando e com espaco em disco.{Style.RESET_ALL}\n")
    
    print("Escolha o nivel de stress:\n")
    print("  1. [BASELINE]  - 1.000 mensagens (rapido)")
    print("  2. [MODERADO]  - 10.000 mensagens (~1 min)")
    print("  3. [ALTO]      - 100.000 mensagens (~10 min)")
    print("  4. [EXTREMO]   - 500.000 mensagens (~1 hora)")
    print("  5. [MAXIMO]    - 1.000.000 mensagens (~2 horas)")
    print("  0. [SAIR]\n")
    
    escolha = input("Digite a opção (1-5): ").strip()
    
    testes = {
        '1': teste_1k_mensagens,
        '2': teste_10k_mensagens,
        '3': teste_100k_mensagens,
        '4': teste_500k_mensagens,
        '5': teste_1m_mensagens
    }
    
    if escolha in testes:
        total, workers, label = testes[escolha]()
        
        print(f"\n{Fore.YELLOW}[AVISO] Voce escolheu: {label}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}   Isso ira gerar {total:,} mensagens!{Style.RESET_ALL}\n")
        
        confirma = input("Confirmar? (s/n): ").strip().lower()
        if confirma == 's':
            resultado = executar_teste_stress(total, workers, label)
            
            print(f"\n{Fore.GREEN}[OK] Teste concluido!{Style.RESET_ALL}")
            print(f"\n{Fore.CYAN}[PROXIMO] PROXIMOS PASSOS:{Style.RESET_ALL}")
            print(f"   1. Verifique as mensagens no Kafka: {total:,} msgs disponiveis")
            print(f"   2. Execute o pipeline para processar:")
            print(f"      {Fore.YELLOW}python demos/kafka_minio_demo.py{Style.RESET_ALL}")
            print(f"   3. Monitore em: http://localhost:9090/metrics (Prometheus)")
            print(f"   4. Visualize no MinIO: http://localhost:9001\n")
        else:
            print("Teste cancelado.")
    
    elif escolha == '0':
        print("Saindo...")
    
    else:
        print(f"{Fore.RED}Opção inválida!{Style.RESET_ALL}")

if __name__ == "__main__":
    main()
