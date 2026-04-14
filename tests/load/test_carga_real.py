"""
[TESTE] TESTE DE CARGA COM DADOS REAIS
==================================
Usa Yahoo Finance API para buscar cotacoes reais e testar o pipeline
"""
import time
from datetime import datetime
import sys
import os
from colorama import init, Fore, Style
from kafka import KafkaProducer
import json
import yfinance as yf

# Adicionar src ao path
sys.path.insert(0, os.path.abspath('.'))
os.environ['PYTHONPATH'] = os.path.abspath('.')

from src.pipeline.orchestrator import PipelineOrchestrator

init()

# ============================================================================
# LISTA DE AÇÕES REAIS PARA TESTE
# ============================================================================

# Brasil (B3)
ACOES_BRASIL = [
    'PETR4.SA', 'VALE3.SA', 'ITUB4.SA', 'BBDC4.SA', 'ABEV3.SA',
    'BBAS3.SA', 'WEGE3.SA', 'B3SA3.SA', 'RENT3.SA', 'SUZB3.SA',
    'RAIL3.SA', 'JBSS3.SA', 'MGLU3.SA', 'LREN3.SA', 'ECOR3.SA'
]

# EUA (NYSE/NASDAQ)
ACOES_EUA = [
    'AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA',
    'META', 'NVDA', 'JPM', 'V', 'JNJ',
    'WMT', 'UNH', 'MA', 'HD', 'PG'
]

# Europeu (algumas principais)
ACOES_EUROPA = [
    'SAP', 'SIE.DE', 'VOW3.DE', 'AIR.PA', 'SAN'
]

# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================

def buscar_cotacao_real(ticker):
    """Busca cotação REAL da Yahoo Finance"""
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period='1d', interval='1m')
        
        if hist.empty:
            return None
        
        latest = hist.iloc[-1]
        
        return {
            'ticker': ticker,
            'timestamp': datetime.now().isoformat(),
            'price': float(latest['Close']),
            'open': float(latest['Open']),
            'high': float(latest['High']),
            'low': float(latest['Low']),
            'volume': int(latest['Volume']),
            'source': 'yahoo_finance'
        }
    except Exception as e:
        print(f"   {Fore.RED}[ERRO] Erro em {ticker}: {e}{Style.RESET_ALL}")
        return None

def enviar_para_kafka(producer, mensagens):
    """Envia mensagens para Kafka em lote"""
    enviadas = 0
    erros = 0
    
    for msg in mensagens:
        if msg:
            try:
                producer.send('stock-prices', msg)
                enviadas += 1
            except Exception as e:
                erros += 1
    
    producer.flush()
    return enviadas, erros

# ============================================================================
# CENÁRIOS DE TESTE
# ============================================================================

def teste_leve():
    """Teste Leve: 5 ações brasileiras"""
    return ACOES_BRASIL[:5], "Teste Leve (5 ações BR)"

def teste_medio():
    """Teste Médio: 15 ações (BR + EUA)"""
    return ACOES_BRASIL[:10] + ACOES_EUA[:5], "Teste Médio (15 ações BR+EUA)"

def teste_pesado():
    """Teste Pesado: 30 ações (BR + EUA + Europa)"""
    return ACOES_BRASIL + ACOES_EUA[:10] + ACOES_EUROPA, "Teste Pesado (30 ações)"

def teste_extremo():
    """Teste Extremo: 40 ações (tudo)"""
    return ACOES_BRASIL + ACOES_EUA + ACOES_EUROPA, "Teste Extremo (40 ações)"

# ============================================================================
# EXECUTOR DO TESTE
# ============================================================================

def executar_teste_carga(tickers, label, num_ciclos=5):
    """
    Executa teste de carga com dados reais
    
    Args:
        tickers: Lista de tickers para buscar
        label: Nome do teste
        num_ciclos: Quantos ciclos de coleta fazer
    """
    print(f"\n{Fore.GREEN}{'='*80}{Style.RESET_ALL}")
    print(f"{Fore.GREEN}🚀 {label.upper()}{Style.RESET_ALL}")
    print(f"{Fore.GREEN}{'='*80}{Style.RESET_ALL}\n")
    
    print(f"📊 Configuração:")
    print(f"   • Tickers: {len(tickers)} ações")
    print(f"   • Ciclos: {num_ciclos}")
    print(f"   • Total de mensagens esperadas: {len(tickers) * num_ciclos}")
    print(f"   • Fonte: Yahoo Finance API (dados REAIS)\n")
    
    # Conectar Kafka
    try:
        producer = KafkaProducer(
            bootstrap_servers='localhost:9092',
            value_serializer=lambda v: json.dumps(v).encode('utf-8'),
            acks='all',
            compression_type='gzip'
        )
        print(f"{Fore.GREEN}[OK] Kafka conectado!{Style.RESET_ALL}\n")
    except Exception as e:
        print(f"{Fore.RED}[ERRO] Erro ao conectar Kafka: {e}{Style.RESET_ALL}")
        return
    
    # ========================================================================
    # FASE 1: COLETAR E ENVIAR DADOS REAIS
    # ========================================================================
    
    print(f"{Fore.CYAN}FASE 1: Coleta e Envio de Dados Reais{Style.RESET_ALL}\n")
    
    total_enviadas = 0
    total_erros = 0
    tempo_inicio_coleta = time.time()
    
    for ciclo in range(1, num_ciclos + 1):
        print(f"  Ciclo {ciclo}/{num_ciclos}:")
        
        # Buscar cotações reais
        mensagens = []
        inicio_busca = time.time()
        
        for ticker in tickers:
            msg = buscar_cotacao_real(ticker)
            if msg:
                mensagens.append(msg)
                print(f"     [OK] {ticker}: ${msg['price']:.2f}")
        
        tempo_busca = time.time() - inicio_busca
        
        # Enviar para Kafka
        enviadas, erros = enviar_para_kafka(producer, mensagens)
        total_enviadas += enviadas
        total_erros += erros
        
        print(f"     {Fore.GREEN}[OK] Enviadas: {enviadas} | Erros: {erros} | Tempo: {tempo_busca:.2f}s{Style.RESET_ALL}\n")
        
        # Pequeno delay entre ciclos (evitar rate limit da API)
        if ciclo < num_ciclos:
            time.sleep(2)
    
    tempo_total_coleta = time.time() - tempo_inicio_coleta
    producer.close()
    
    print(f"\n{Fore.CYAN}[RESUMO] Resumo da Coleta:{Style.RESET_ALL}")
    print(f"   • Mensagens enviadas: {total_enviadas}")
    print(f"   • Erros: {total_erros}")
    print(f"   • Tempo total: {tempo_total_coleta:.2f}s")
    print(f"   • Taxa: {total_enviadas/tempo_total_coleta:.1f} msg/s")
    
    # ========================================================================
    # FASE 2: PROCESSAR PIPELINE (BRONZE -> SILVER -> GOLD)
    # ========================================================================
    
    print(f"\n{Fore.CYAN}FASE 2: Processamento do Pipeline{Style.RESET_ALL}\n")
    print(f"Aguarde: Kafka -> Bronze -> Silver -> Gold...\n")
    
    tempo_inicio_pipeline = time.time()
    
    try:
        orchestrator = PipelineOrchestrator()
        orchestrator.run()
        
        tempo_total_pipeline = time.time() - tempo_inicio_pipeline
        
        print(f"\n{Fore.GREEN}[OK] Pipeline concluido!{Style.RESET_ALL}")
        print(f"   Tempo: {tempo_total_pipeline:.2f}s\n")
        
    except Exception as e:
        tempo_total_pipeline = time.time() - tempo_inicio_pipeline
        print(f"\n{Fore.RED}[ERRO] Erro no pipeline: {e}{Style.RESET_ALL}\n")
    
    # ========================================================================
    # FASE 3: RELATÓRIO FINAL
    # ========================================================================
    
    print(f"\n{Fore.YELLOW}{'='*80}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}📈 RELATÓRIO FINAL - {label}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}{'='*80}{Style.RESET_ALL}\n")
    
    tempo_total = tempo_total_coleta + tempo_total_pipeline
    
    print(f"[METRICAS] Metricas Gerais:")
    print(f"   • Tickers testados: {len(tickers)}")
    print(f"   • Mensagens enviadas: {total_enviadas}")
    print(f"   • Erros na coleta: {total_erros}")
    print(f"   • Taxa de sucesso: {(total_enviadas/(total_enviadas+total_erros)*100) if (total_enviadas+total_erros) > 0 else 0:.1f}%\n")
    
    print(f"⏱️  Performance:")
    print(f"   • Tempo de coleta: {tempo_total_coleta:.2f}s")
    print(f"   • Tempo de pipeline: {tempo_total_pipeline:.2f}s")
    print(f"   • Tempo total: {tempo_total:.2f}s")
    print(f"   • Throughput geral: {total_enviadas/tempo_total:.1f} msg/s\n")
    
    # Definir se passou
    limite_tempo = {
        5: 30,    # 5 ações: máx 30s
        15: 60,   # 15 ações: máx 60s
        30: 120,  # 30 ações: máx 120s
        40: 180   # 40 ações: máx 180s
    }.get(len(tickers), 300)
    
    if tempo_total <= limite_tempo:
        print(f"{Fore.GREEN}[OK] TESTE PASSOU! (Tempo: {tempo_total:.2f}s < Limite: {limite_tempo}s){Style.RESET_ALL}")
    else:
        print(f"{Fore.YELLOW}[AVISO] TESTE LENTO (Tempo: {tempo_total:.2f}s > Limite: {limite_tempo}s){Style.RESET_ALL}")
    
    print(f"\n{Fore.YELLOW}{'='*80}{Style.RESET_ALL}\n")
    
    return {
        'tickers': len(tickers),
        'mensagens': total_enviadas,
        'tempo_total': tempo_total,
        'throughput': total_enviadas/tempo_total if tempo_total > 0 else 0,
        'passou': tempo_total <= limite_tempo
    }

# ============================================================================
# MENU PRINCIPAL
# ============================================================================

def main():
    print(f"\n{Fore.CYAN}{'='*80}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}🔬 TESTE DE CARGA COM DADOS REAIS (Yahoo Finance){Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL}\n")
    
    print("Escolha o cenário de teste:\n")
    print("  1. 🟢 Leve      - 5 ações brasileiras (PETR4, VALE3, etc)")
    print("  2. 🟡 Médio     - 15 ações (Brasil + EUA)")
    print("  3. 🟠 Pesado    - 30 ações (BR + EUA + Europa)")
    print("  4. 🔴 Extremo   - 40 ações (todas as disponíveis)")
    print("  5. [TODOS]   - Executar todos os testes em sequencia")
    print("  0. [SAIR]\n")
    
    escolha = input("Digite a opção (1-5): ").strip()
    
    resultados = []
    
    if escolha == '1':
        tickers, label = teste_leve()
        resultado = executar_teste_carga(tickers, label, num_ciclos=3)
        resultados.append(resultado)
        
    elif escolha == '2':
        tickers, label = teste_medio()
        resultado = executar_teste_carga(tickers, label, num_ciclos=3)
        resultados.append(resultado)
        
    elif escolha == '3':
        tickers, label = teste_pesado()
        resultado = executar_teste_carga(tickers, label, num_ciclos=2)
        resultados.append(resultado)
        
    elif escolha == '4':
        tickers, label = teste_extremo()
        resultado = executar_teste_carga(tickers, label, num_ciclos=2)
        resultados.append(resultado)
        
    elif escolha == '5':
        # Executar todos
        for teste_func in [teste_leve, teste_medio, teste_pesado, teste_extremo]:
            tickers, label = teste_func()
            ciclos = 3 if len(tickers) <= 15 else 2
            resultado = executar_teste_carga(tickers, label, num_ciclos=ciclos)
            resultados.append(resultado)
            print(f"\n{Fore.CYAN}⏸️  Aguardando 10 segundos antes do próximo teste...{Style.RESET_ALL}\n")
            time.sleep(10)
    
    elif escolha == '0':
        print("Saindo...")
        return
    
    else:
        print(f"{Fore.RED}Opção inválida!{Style.RESET_ALL}")
        return
    
    # Resumo final se executou múltiplos testes
    if len(resultados) > 1:
        print(f"\n{Fore.GREEN}{'='*80}{Style.RESET_ALL}")
        print(f"{Fore.GREEN}[RESUMO GERAL] RESUMO GERAL DOS TESTES{Style.RESET_ALL}")
        print(f"{Fore.GREEN}{'='*80}{Style.RESET_ALL}\n")
        
        for i, r in enumerate(resultados, 1):
            status = "[OK] PASSOU" if r['passou'] else "[AVISO] LENTO"
            print(f"Teste {i}: {r['tickers']} acoes | {r['mensagens']} msgs | {r['tempo_total']:.1f}s | {r['throughput']:.1f} msg/s | {status}")
        
        print(f"\n{Fore.GREEN}{'='*80}{Style.RESET_ALL}\n")

if __name__ == "__main__":
    main()
