#!/usr/bin/env python3
"""
Pipeline Single Run - Cloud Cron Job
=====================================
Versão otimizada para Render Cron Jobs (free tier)
Roda 1 ciclo completo e termina, perfeito para agendamento

Uso:
    python pipeline_single_run.py
    
Render Cron: Schedule "*/3 * * * *" (a cada 3 minutos)
"""

import os
import sys
import time
from datetime import datetime
from src.config.settings import KAFKA_BOOTSTRAP_SERVERS, KAFKA_TOPIC, YAHOO_TICKERS

# Configuração para cloud (intervalo maior para não estourar free tier)
FETCH_INTERVAL_CLOUD = 180  # 3 minutos (10k msgs/dia no Upstash free)
TICKERS_CLOUD = YAHOO_TICKERS.split(',')[:15] if YAHOO_TICKERS else [
    'PETR4.SA', 'VALE3.SA', 'ITUB4.SA', 'BBDC4.SA', 'ABEV3.SA',
    'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA'
]

def run_single_cycle():
    """Execute um único ciclo do pipeline"""
    
    print(f"\n{'='*60}")
    print(f"🚀 PIPELINE CLOUD - Single Run")
    print(f"⏰ Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")
    
    try:
        # Import aqui para evitar erros se dependências não instaladas
        from src.orchestration.pipeline_orchestrator import PipelineOrchestrator
        from src.monitoring.observability import ObservabilityExporter
        
        # Inicializar componentes
        print("📊 Inicializando observabilidade...")
        observability = ObservabilityExporter()
        
        print("🎯 Inicializando orchestrator...")
        orchestrator = PipelineOrchestrator(
            kafka_bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
            kafka_topic=KAFKA_TOPIC,
            observability_exporter=observability
        )
        
        # Executar 1 ciclo
        print(f"\n🔄 Executando ciclo único...")
        print(f"   Tickers: {len(TICKERS_CLOUD)} ({', '.join(TICKERS_CLOUD[:3])}...)")
        print(f"   Kafka: {KAFKA_BOOTSTRAP_SERVERS}")
        print(f"   Topic: {KAFKA_TOPIC}\n")
        
        start_time = time.time()
        
        # Processar
        result = orchestrator.run_cycle(tickers=TICKERS_CLOUD)
        
        duration = time.time() - start_time
        
        # Resultados
        print(f"\n{'='*60}")
        print(f"✅ CICLO COMPLETADO")
        print(f"{'='*60}")
        print(f"⏱️  Duração: {duration:.2f}s")
        print(f"📨 Mensagens enviadas: {result.get('messages_sent', 0)}")
        print(f"🗄️  Registros Bronze: {result.get('bronze_count', 0)}")
        print(f"✨ Registros Silver: {result.get('silver_count', 0)}")
        print(f"🏆 Registros Gold: {result.get('gold_count', 0)}")
        print(f"📈 Qualidade: {result.get('quality_score', 0):.1f}%")
        print(f"{'='*60}\n")
        
        # Export métricas finais
        observability.export_metrics(result.get('metrics', {}))
        
        return 0
        
    except KeyboardInterrupt:
        print("\n   Interrompido pelo usuário")
        return 1
        
    except Exception as e:
        print(f"\n❌ ERRO: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    print(f"""
╔════════════════════════════════════════════════════════════╗
║                                                            ║
║        SANTANDER DATA PIPELINE - Cloud Single Run         ║
║                      Cron Job Mode                         ║
║                                                            ║
╚════════════════════════════════════════════════════════════╝
    """)
    
    # Verificar ambiente
    environment = os.getenv('ENVIRONMENT', 'local')
    print(f"🌐 Ambiente: {environment.upper()}")
    
    if environment == "local":
        print("   ATENÇÃO: Rodando em modo LOCAL")
        print("   Para cloud, defina: ENVIRONMENT=cloud\n")
    
    # Executar
    exit_code = run_single_cycle()
    
    sys.exit(exit_code)
