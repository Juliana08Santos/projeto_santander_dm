#!/usr/bin/env python3
"""
Pipeline Cloud Keepalive - Always-On Mode
=========================================
Versão com endpoint HTTP para evitar que Render durma
Usa UptimeRobot (grátis) para fazer ping a cada 5 minutos

Uso:
    ENVIRONMENT=cloud python pipeline_cloud_keepalive.py
    
UptimeRobot: Monitor https://seu-app.onrender.com/health (5min interval)
"""

import os
import time
import threading
from datetime import datetime
from flask import Flask, jsonify
from src.config.settings import KAFKA_BOOTSTRAP_SERVERS, KAFKA_TOPIC, YAHOO_TICKERS

# Flask App para health checks
app = Flask(__name__)

# Estado global do pipeline
pipeline_state = {
    'status': 'starting',
    'last_run': None,
    'total_cycles': 0,
    'total_messages': 0,
    'total_records': {'bronze': 0, 'silver': 0, 'gold': 0},
    'last_error': None,
    'uptime_start': datetime.now().isoformat()
}

# Configuração para cloud
FETCH_INTERVAL_CLOUD = 180  # 3 minutos
TICKERS_CLOUD = YAHOO_TICKERS.split(',')[:15] if YAHOO_TICKERS else [
    'PETR4.SA', 'VALE3.SA', 'ITUB4.SA', 'BBDC4.SA', 'ABEV3.SA',
    'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA'
]

# ============ ENDPOINTS HTTP ============

@app.route('/')
def index():
    """Homepage com status"""
    return jsonify({
        'service': 'Santander Data Pipeline',
        'version': '1.0.0-cloud',
        'environment': os.getenv('ENVIRONMENT', 'local'),
        'status': pipeline_state['status'],
        'endpoints': {
            '/health': 'Health check (for UptimeRobot)',
            '/status': 'Detailed pipeline status',
            '/metrics': 'Prometheus metrics'
        }
    })

@app.route('/health')
def health():
    """
    Health check endpoint para UptimeRobot
    Retorna 200 OK se pipeline está rodando
    """
    is_healthy = pipeline_state['status'] in ['running', 'idle']
    
    return jsonify({
        'status': 'healthy' if is_healthy else 'unhealthy',
        'timestamp': datetime.now().isoformat(),
        'last_run': pipeline_state['last_run'],
        'total_cycles': pipeline_state['total_cycles']
    }), 200 if is_healthy else 503

@app.route('/status')
def status():
    """Status detalhado do pipeline"""
    uptime = datetime.now() - datetime.fromisoformat(pipeline_state['uptime_start'])
    
    return jsonify({
        **pipeline_state,
        'uptime_seconds': int(uptime.total_seconds()),
        'uptime_formatted': str(uptime).split('.')[0],
        'kafka': KAFKA_BOOTSTRAP_SERVERS,
        'topic': KAFKA_TOPIC,
        'tickers': TICKERS_CLOUD,
        'interval_seconds': FETCH_INTERVAL_CLOUD
    })

@app.route('/wake')
def wake():
    """Endpoint para 'acordar' o serviço (mesmo já acordado)"""
    return jsonify({
        'message': 'Service is awake',
        'status': pipeline_state['status'],
        'timestamp': datetime.now().isoformat()
    })

@app.route('/metrics')
def metrics():
    """
    Métricas no formato Prometheus
    (compatível com Grafana Cloud)
    """
    output = []
    
    # Help e type
    output.append('# HELP pipeline_cycles_total Total pipeline cycles executed')
    output.append('# TYPE pipeline_cycles_total counter')
    output.append(f'pipeline_cycles_total {pipeline_state["total_cycles"]}')
    
    output.append('# HELP pipeline_messages_total Total messages sent to Kafka')
    output.append('# TYPE pipeline_messages_total counter')
    output.append(f'pipeline_messages_total {pipeline_state["total_messages"]}')
    
    output.append('# HELP pipeline_records_total Total records by layer')
    output.append('# TYPE pipeline_records_total counter')
    for layer, count in pipeline_state['total_records'].items():
        output.append(f'pipeline_records_total{{layer="{layer}"}} {count}')
    
    output.append('# HELP pipeline_status Pipeline status (1=running, 0=stopped)')
    output.append('# TYPE pipeline_status gauge')
    status_value = 1 if pipeline_state['status'] == 'running' else 0
    output.append(f'pipeline_status {status_value}')
    
    return '\n'.join(output), 200, {'Content-Type': 'text/plain; charset=utf-8'}

# ============ PIPELINE THREAD ============

def run_pipeline_loop():
    """
    Loop principal do pipeline
    Roda em thread separada do Flask
    """
    global pipeline_state
    
    try:
        from src.orchestration.pipeline_orchestrator import PipelineOrchestrator
        from src.monitoring.observability import ObservabilityExporter
        
        print("\n📊 Inicializando componentes...")
        observability = ObservabilityExporter()
        orchestrator = PipelineOrchestrator(
            kafka_bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
            kafka_topic=KAFKA_TOPIC,
            observability_exporter=observability
        )
        
        pipeline_state['status'] = 'running'
        print("✅ Pipeline iniciado!\n")
        
        while True:
            try:
                print(f"\n{'='*60}")
                print(f"🔄 Ciclo #{pipeline_state['total_cycles'] + 1}")
                print(f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"{'='*60}\n")
                
                # Executar ciclo
                result = orchestrator.run_cycle(tickers=TICKERS_CLOUD)
                
                # Atualizar estado
                pipeline_state['last_run'] = datetime.now().isoformat()
                pipeline_state['total_cycles'] += 1
                pipeline_state['total_messages'] += result.get('messages_sent', 0)
                pipeline_state['total_records']['bronze'] += result.get('bronze_count', 0)
                pipeline_state['total_records']['silver'] += result.get('silver_count', 0)
                pipeline_state['total_records']['gold'] += result.get('gold_count', 0)
                pipeline_state['last_error'] = None
                
                # Log resultado
                print(f"✅ Ciclo completado")
                print(f"   Mensagens: {result.get('messages_sent', 0)}")
                print(f"   Bronze: {result.get('bronze_count', 0)}")
                print(f"   Silver: {result.get('silver_count', 0)}")
                print(f"   Gold: {result.get('gold_count', 0)}")
                print(f"   Qualidade: {result.get('quality_score', 0):.1f}%\n")
                
                # Export métricas
                observability.export_metrics(result.get('metrics', {}))
                
                # Aguardar próximo ciclo
                print(f"⏳ Aguardando {FETCH_INTERVAL_CLOUD}s até próximo ciclo...\n")
                time.sleep(FETCH_INTERVAL_CLOUD)
                
            except Exception as e:
                print(f"❌ Erro no ciclo: {str(e)}")
                pipeline_state['last_error'] = str(e)
                pipeline_state['status'] = 'error'
                time.sleep(60)  # Espera 1 min antes de tentar novamente
                pipeline_state['status'] = 'running'
                
    except Exception as e:
        print(f"❌ ERRO FATAL: {str(e)}")
        pipeline_state['status'] = 'crashed'
        pipeline_state['last_error'] = str(e)
        import traceback
        traceback.print_exc()

# ============ MAIN ============

if __name__ == '__main__':
    print(f"""
╔════════════════════════════════════════════════════════════╗
║                                                            ║
║        SANTANDER DATA PIPELINE - Cloud Keepalive          ║
║                   Always-On Mode                           ║
║                                                            ║
╚════════════════════════════════════════════════════════════╝

📋 Configuração:
   • Ambiente: {os.getenv('ENVIRONMENT', 'local').upper()}
   • Kafka: {KAFKA_BOOTSTRAP_SERVERS}
   • Topic: {KAFKA_TOPIC}
   • Tickers: {len(TICKERS_CLOUD)} ({', '.join(TICKERS_CLOUD[:3])}...)
   • Intervalo: {FETCH_INTERVAL_CLOUD}s (3 minutos)

🌐 Endpoints HTTP:
   • /           → Service info
   • /health     → Health check (UptimeRobot)
   • /status     → Detailed status
   • /metrics    → Prometheus metrics
   • /wake       → Keep alive ping

🔧 UptimeRobot Setup:
   1. Cadastre em https://uptimerobot.com (grátis)
   2. Add Monitor → HTTP(s)
   3. URL: https://seu-app.onrender.com/health
   4. Monitoring Interval: 5 minutes
   5. Save → Pipeline nunca dorme! ✅

🚀 Iniciando...
    """)
    
    # Iniciar pipeline em thread separada
    pipeline_thread = threading.Thread(target=run_pipeline_loop, daemon=True)
    pipeline_thread.start()
    
    # Iniciar Flask (porta 8080 para Render)
    port = int(os.getenv('PORT', 8080))
    print(f"\n🌐 Flask iniciando na porta {port}...\n")
    
    app.run(
        host='0.0.0.0',
        port=port,
        debug=False,
        threaded=True
    )
