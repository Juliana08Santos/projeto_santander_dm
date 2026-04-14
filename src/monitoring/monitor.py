"""
Pipeline Monitor - Mantém métricas do Prometheus ativas
Executa o pipeline continuamente e expõe métricas para Grafana
"""
import time
import json
import random
from colorama import Fore, Style, init
from src.pipeline.orchestrator import PipelineOrchestrator
from kafka import KafkaProducer

init(autoreset=True)

print(f"\n{Fore.CYAN}{'='*70}")
print(f"{Fore.CYAN}  MONITOR DE PIPELINE - MÉTRICAS CONTÍNUAS")
print(f"{Fore.CYAN}{'='*70}\n")

print(f"{Fore.YELLOW}[INFO] Este script mantém as métricas ativas para o Grafana")
print(f"{Fore.YELLOW}[INFO] Pressione Ctrl+C para parar\n")

# Inicializar orchestrator para manter o exporter ativo
print(f"{Fore.CYAN}[1/3] Inicializando Prometheus Exporter...")
orchestrator = PipelineOrchestrator()
print(f"{Fore.GREEN}✓ Exporter ativo em: http://localhost:9090/metrics\n")

# Producer para gerar dados periódicos
print(f"{Fore.CYAN}[2/3] Configurando produtor Kafka...")
producer = KafkaProducer(
    bootstrap_servers='localhost:9092',
    value_serializer=lambda v: json.dumps(v).encode('utf-8')
)
tickers = ['PETR4.SA', 'VALE3.SA', 'ITUB4.SA', 'BBDC4.SA', 'ABEV3.SA']
print(f"{Fore.GREEN}✓ Produtor configurado\n")

print(f"{Fore.CYAN}[3/3] Iniciando monitoramento contínuo...\n")
print(f"{Fore.WHITE}{'='*70}")
print(f"{Fore.GREEN}  GRAFANA: {Fore.WHITE}http://localhost:3000")
print(f"{Fore.GREEN}  PROMETHEUS: {Fore.WHITE}http://localhost:9090")
print(f"{Fore.GREEN}  MÉTRICAS: {Fore.WHITE}http://localhost:9090/metrics")
print(f"{Fore.WHITE}{'='*70}\n")

cycle = 0
try:
    while True:
        cycle += 1
        print(f"\n{Fore.CYAN}[CICLO {cycle}] {time.strftime('%H:%M:%S')}")
        
        # Produzir dados
        num_messages = random.randint(50, 150)
        print(f"{Fore.YELLOW}  Produzindo {num_messages} mensagens...")
        for i in range(num_messages):
            data = {
                'ticker': random.choice(tickers),
                'price': round(random.uniform(20, 100), 2),
                'volume': random.randint(1000000, 10000000),
                'timestamp': time.time()
            }
            producer.send('stock-prices', value=data)
        producer.flush()
        print(f"{Fore.GREEN}  ✓ {num_messages} mensagens enviadas")
        
        # Processar pipeline
        print(f"{Fore.YELLOW}  Processando pipeline...")
        try:
            orchestrator.run()
            print(f"{Fore.GREEN}  ✓ Pipeline completo")
        except Exception as e:
            print(f"{Fore.RED}  ✗ Erro: {str(e)[:100]}")
        
        # Aguardar próximo ciclo
        wait_time = 20
        for i in range(wait_time, 0, -1):
            print(f"\r{Fore.CYAN}  Próximo ciclo em: {i:2d}s", end='', flush=True)
            time.sleep(1)
        print()  # Nova linha
        
except KeyboardInterrupt:
    print(f"\n\n{Fore.YELLOW}Encerrando monitor...")
    producer.close()
    print(f"{Fore.GREEN}✓ Monitor finalizado\n")
