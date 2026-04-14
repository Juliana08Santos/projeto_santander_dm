"""
Pipeline Real-Time com Dados Reais (Yahoo Finance)
Mantém métricas ativas para Grafana/Prometheus
"""
import time
import json
from datetime import datetime
from colorama import Fore, Style, init
from kafka import KafkaProducer
from src.pipeline.orchestrator import PipelineOrchestrator

init(autoreset=True)

# Importar dados reais do Yahoo Finance
try:
    import yfinance as yf
    USE_REAL_DATA = True
except ImportError:
    USE_REAL_DATA = False
    print(f"{Fore.YELLOW}[AVISO] yfinance não instalado, usando dados sintéticos")

print(f"\n{Fore.CYAN}{'='*70}")
print(f"{Fore.CYAN}  PIPELINE REAL-TIME - DADOS REAIS")
print(f"{Fore.CYAN}{'='*70}\n")

print(f"{Fore.GREEN}✓ Modo: {'DADOS REAIS (Yahoo Finance)' if USE_REAL_DATA else 'DADOS SINTÉTICOS'}")
print(f"{Fore.YELLOW}  Pressione Ctrl+C para parar\n")

# 1. Inicializar Orchestrator (inicia exporter na porta 8000)
print(f"{Fore.CYAN}[1/2] Inicializando Prometheus Exporter...")
orchestrator = PipelineOrchestrator()
print(f"{Fore.GREEN}✓ Exporter ativo em: http://localhost:8000/metrics")
print(f"{Fore.GREEN}✓ ObservabilityExporter configurado\n")

# 2. Configurar Kafka Producer
print(f"{Fore.CYAN}[2/2] Configurando Kafka Producer...")
producer = KafkaProducer(
    bootstrap_servers='localhost:9092',
    value_serializer=lambda v: json.dumps(v).encode('utf-8'),
    compression_type='gzip',
    batch_size=16384
)
print(f"{Fore.GREEN}✓ Producer configurado\n")

# Tickers brasileiros e americanos
TICKERS_BR = ['PETR4.SA', 'VALE3.SA', 'ITUB4.SA', 'BBDC4.SA', 'ABEV3.SA', 
              'MGLU3.SA', 'B3SA3.SA', 'WEGE3.SA', 'RENT3.SA', 'LREN3.SA']
TICKERS_US = ['AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA']

ALL_TICKERS = TICKERS_BR + TICKERS_US

print(f"{Fore.WHITE}{'='*70}")
print(f"{Fore.GREEN}  GRAFANA: {Fore.WHITE}http://localhost:3000 (admin/admin)")
print(f"{Fore.GREEN}  PROMETHEUS: {Fore.WHITE}http://localhost:9090")
print(f"{Fore.GREEN}  MÉTRICAS: {Fore.WHITE}http://localhost:8000/metrics")
print(f"{Fore.WHITE}{'='*70}\n")

def get_real_stock_data(tickers):
    """Busca dados reais do Yahoo Finance"""
    try:
        data_list = []
        for ticker in tickers:
            stock = yf.Ticker(ticker)
            info = stock.history(period='1d', interval='1m')
            
            if not info.empty:
                latest = info.iloc[-1]
                data = {
                    'ticker': ticker,
                    'price': float(latest['Close']),
                    'volume': int(latest['Volume']),
                    'timestamp': time.time(),
                    'source': 'yahoo_finance'
                }
                data_list.append(data)
        
        return data_list
    except Exception as e:
        print(f"{Fore.RED}  ✗ Erro ao buscar dados: {str(e)[:80]}")
        return []

def get_synthetic_data(tickers):
    """Gera dados sintéticos"""
    import random
    data_list = []
    for ticker in tickers:
        data = {
            'ticker': ticker,
            'price': round(random.uniform(20, 150), 2),
            'volume': random.randint(1000000, 15000000),
            'timestamp': time.time(),
            'source': 'synthetic'
        }
        data_list.append(data)
    return data_list

cycle = 0
try:
    while True:
        cycle += 1
        print(f"\n{Fore.CYAN}{'='*70}")
        print(f"{Fore.CYAN}[CICLO {cycle}] {datetime.now().strftime('%H:%M:%S')}")
        print(f"{Fore.CYAN}{'='*70}\n")
        
        # Produzir dados reais
        if USE_REAL_DATA:
            print(f"{Fore.YELLOW}  Buscando cotações reais do Yahoo Finance...")
            stock_data = get_real_stock_data(ALL_TICKERS)
        else:
            print(f"{Fore.YELLOW}  Gerando dados sintéticos...")
            stock_data = get_synthetic_data(ALL_TICKERS)
        
        if stock_data:
            print(f"{Fore.GREEN}  ✓ {len(stock_data)} ações obtidas")
            
            # Enviar para Kafka
            print(f"{Fore.YELLOW}  Enviando para Kafka...")
            messages_sent = 0
            for data in stock_data:
                # Enviar múltiplas vezes para ter volume
                for _ in range(10):
                    producer.send('stock-prices', value=data)
                    messages_sent += 1
            
            producer.flush()
            print(f"{Fore.GREEN}  ✓ {messages_sent} mensagens enviadas\n")
            
            # Processar pipeline
            print(f"{Fore.YELLOW}  Processando Pipeline (Bronze → Silver → Gold)...")
            try:
                orchestrator.run()
                print(f"{Fore.GREEN}  ✓ Pipeline executado com sucesso\n")
            except Exception as e:
                print(f"{Fore.RED}  ✗ Erro no pipeline: {str(e)[:100]}\n")
        else:
            print(f"{Fore.RED}  ✗ Nenhum dado obtido, pulando ciclo\n")
        
        # Aguardar próximo ciclo
        wait_time = 30  # 30 segundos entre ciclos
        print(f"{Fore.CYAN}Próximo ciclo em {wait_time}s...")
        for i in range(wait_time, 0, -1):
            print(f"\r{Fore.WHITE}  Aguardando: {i:2d}s", end='', flush=True)
            time.sleep(1)
        print()  # Nova linha
        
except KeyboardInterrupt:
    print(f"\n\n{Fore.YELLOW}Encerrando pipeline...")
    producer.close()
    print(f"{Fore.GREEN}✓ Pipeline finalizado\n")
