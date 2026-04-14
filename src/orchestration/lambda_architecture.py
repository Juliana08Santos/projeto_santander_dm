"""
Lambda Architecture - Orchestrator
Orquestrador principal da arquitetura Lambda

Integra:
- Batch Layer: Processamento D-1 com alta precisão
- Speed Layer: Streaming em tempo real
- Serving Layer: Merge e disponibilização

Observabilidade:
- Tracing distribuído (GAP-006): Full E2E visibility no Jaeger
- Spans customizados para cada layer (Batch, Speed, Serving)
- Correlação automática de traces entre componentes

Diagrama:
┌─────────────────────────────────────────────────────────────┐
│                    DATA SOURCES                             │
│              (Yahoo Finance, BCB, Others)                   │
└─────────────┬─────────────────────────────┬─────────────────┘
              │                             │
        ┌─────▼──────┐              ┌──────▼──────┐
        │ BATCH ETL  │              │   KAFKA     │
        │  (Daily)   │              │  (Streaming)│
        └─────┬──────┘              └──────┬──────┘
              │                             │
      ┌───────▼────────┐           ┌──────▼──────────┐
      │  BATCH LAYER   │           │  SPEED LAYER    │
      │  (PostgreSQL)  │           │    (Redis)      │
      │ High Precision │           │ Low Latency     │
      └───────┬────────┘           └──────┬──────────┘
              │                           │
              └─────────┬─────────────────┘
                      ┌─▼────────────────┐
                      │ SERVING LAYER    │
                      │ (Merge + Cache)  │
                      └─┬────────────────┘
                        │
                  ┌─────▼──────┐
                  │  REST API  │
                  │  (FastAPI) │
                  └────────────┘
"""

import logging
from datetime import datetime
from typing import Dict, Optional
import threading
import time

from src.orchestration.batch_layer import BatchLayer
from src.orchestration.speed_layer import SpeedLayer
from src.orchestration.serving_layer import ServingLayer
from src.utils.logger import get_logger

# Observabilidade: Tracing Distribuído (GAP-006) - Comentado temporariamente
# de src.observability import trace_function, get_tracer, add_span_attributes, get_current_trace_id

logger = get_logger(__name__)
# tracer = get_tracer(__name__)  # Comentado


class LambdaArchitecture:
    """
    Orquestrador da Arquitetura Lambda
    Gerencia todas as camadas de forma integrada
    """
    
    def __init__(
        self,
        batch_layer: Optional[BatchLayer] = None,
        speed_layer: Optional[SpeedLayer] = None,
        serving_layer: Optional[ServingLayer] = None
    ):
        """
        Inicializar Lambda Architecture
        
        Argumentos:
            batch_layer: Instância do Batch Layer
            speed_layer: Instância do Speed Layer
            serving_layer: Instância do Serving Layer
        """
        logger.info("Initializing Lambda Architecture")
        
        self.batch_layer = batch_layer or BatchLayer()
        self.speed_layer = speed_layer or SpeedLayer()
        self.serving_layer = serving_layer or ServingLayer(
            batch_layer=self.batch_layer,
            speed_layer=self.speed_layer
        )
        
        # Control flags
        self.speed_layer_running = False
        self.speed_layer_thread = None
    
    def initialize_batch_layer(self) -> None:
        """Inicializar batch layer (criar views, etc.)"""
        logger.info("Initializing Batch Layer")
        
        try:
            self.batch_layer.create_batch_views()
            logger.info("Batch Layer initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Batch Layer: {e}")
            raise
    
    def start_speed_layer(self, topics: list = None) -> None:
        """
        Iniciar speed layer em background thread
        
        Args:
            topics: Lista de tópicos Kafka
        """
        if self.speed_layer_running:
            logger.warning("Speed Layer already running")
            return
        
        topics = topics or ['stocks']
        
        logger.info(f"Starting Speed Layer with topics: {topics}")
        
        def run_speed_layer():
            self.speed_layer_running = True
            try:
                self.speed_layer.start_streaming(topics)
            except Exception as e:
                logger.error(f"Speed Layer error: {e}")
            finally:
                self.speed_layer_running = False
        
        self.speed_layer_thread = threading.Thread(target=run_speed_layer, daemon=True)
        self.speed_layer_thread.start()
        
        logger.info("Speed Layer started in background")
    
    def stop_speed_layer(self) -> None:
        """Parar speed layer"""
        if not self.speed_layer_running:
            logger.warning("Speed Layer not running")
            return
        
        logger.info("Stopping Speed Layer")
        self.speed_layer_running = False
        
        if self.speed_layer_thread:
            self.speed_layer_thread.join(timeout=5)
        
        logger.info("Speed Layer stopped")
    
    def process_batch(self, execution_date: Optional[datetime] = None) -> Dict:
        """
        Processar batch layer para uma data
        
        Argumentos:
            execution_date: Data de execução (None = ontem)
        
        Retorna:
            Resultado do processamento
        """
        if execution_date is None:
            from datetime import timedelta
            execution_date = datetime.now() - timedelta(days=1)
        
        logger.info(f"Processing Batch Layer for date: {execution_date.date()}")
        
        return self.batch_layer.process_batch(execution_date)
    
    def query(
        self,
        query_type: str,
        **kwargs
    ) -> Dict:
        """
        Executar query via serving layer
        
        Argumentos:
            query_type: Tipo de query ('ticker', 'comparison', 'aggregated')
            **kwargs: Parâmetros da query
        
        Retorna:
            Resultado da query
        """
        logger.info(f"Executing query: {query_type}", extra=kwargs)
        
        if query_type == 'ticker':
            result = self.serving_layer.get_ticker_data(**kwargs)
        elif query_type == 'comparison':
            result = self.serving_layer.get_comparison(**kwargs)
        elif query_type == 'aggregated':
            result = self.serving_layer.get_aggregated_metrics(**kwargs)
        else:
            raise ValueError(f"Unknown query type: {query_type}")
        
        return result.to_dict()
    
    def get_status(self) -> Dict:
        """
        Obter status de todas as camadas
        
        Retorna:
            Status completo
        """
        status = {
            'timestamp': datetime.now().isoformat(),
            'architecture': 'lambda',
            'layers': {}
        }
        
        # Batch Layer status
        try:
            # Verificar if batch layer has recent dados
            from datetime import timedelta
            recent_data = self.batch_layer.get_aggregates(
                start_date=datetime.now() - timedelta(days=1)
            )
            status['layers']['batch'] = {
                'status': 'healthy' if not recent_data.empty else 'no_recent_data',
                'records': len(recent_data) if not recent_data.empty else 0
            }
        except Exception as e:
            status['layers']['batch'] = {
                'status': 'error',
                'error': str(e)
            }
        
        # Speed Layer status
        try:
            latency = self.speed_layer.get_realtime_latency()
            status['layers']['speed'] = {
                'status': latency['status'],
                'latency_ms': latency.get('latency_ms'),
                'running': self.speed_layer_running
            }
        except Exception as e:
            status['layers']['speed'] = {
                'status': 'error',
                'error': str(e),
                'running': self.speed_layer_running
            }
        
        # Serving Layer status
        status['layers']['serving'] = self.serving_layer.get_health_status()
        
        return status
    
    def demo(self, duration_seconds: int = 60) -> None:
        """
        Demonstração da arquitetura Lambda
        
        Argumentos:
            duration_seconds: Duração da demo em segundos
        """
        logger.info(f"Starting Lambda Architecture Demo ({duration_seconds}s)")
        
        print("\n" + "="*60)
        print("LAMBDA ARCHITECTURE DEMO")
        print("="*60 + "\n")
        
        # 1. Initialize
        print("1. Initializing Batch Layer...")
        self.initialize_batch_layer()
        print("   ✓ Batch Layer ready\n")
        
        # 2. Start Speed Layer
        print("2. Starting Speed Layer...")
        self.start_speed_layer()
        time.sleep(2)  # Give it time to start
        print("   ✓ Speed Layer running\n")
        
        # 3. Process batch
        print("3. Processing Batch Layer (yesterday's data)...")
        batch_result = self.process_batch()
        print(f"   ✓ Batch processed: {batch_result['records_processed']} records\n")
        
        # 4. Show status
        print("4. System Status:")
        status = self.get_status()
        for layer, info in status['layers'].items():
            print(f"   {layer.upper()}: {info.get('status', 'unknown')}")
        print()
        
        # 5. Demo queries
        print("5. Demo Queries:\n")
        
        # Consulta 1: Ticker dados
        print("   Query 1: Get PETR4.SA data")
        try:
            result = self.query('ticker', ticker='PETR4.SA')
            print(f"   ✓ Source: {result['source']}")
            print(f"   ✓ Latency: {result['latency_ms']:.2f}ms\n")
        except Exception as e:
            print(f"   ✗ Error: {e}\n")
        
        # Consulta 2: Comparison
        print("   Query 2: Compare multiple tickers")
        try:
            result = self.query('comparison', tickers=['PETR4.SA', 'VALE3.SA'])
            print(f"   ✓ Tickers compared: {len(result['data'])}")
            print(f"   ✓ Latency: {result['latency_ms']:.2f}ms\n")
        except Exception as e:
            print(f"   ✗ Error: {e}\n")
        
        # 6. Wait and show real-time updates
        print(f"6. Monitoring for {duration_seconds}s...")
        end_time = time.time() + duration_seconds
        
        while time.time() < end_time:
            remaining = int(end_time - time.time())
            print(f"   {remaining}s remaining...", end='\r')
            time.sleep(1)
        
        print("\n")
        
        # 7. Cleanup
        print("7. Stopping Speed Layer...")
        self.stop_speed_layer()
        print("   ✓ Speed Layer stopped\n")
        
        print("="*60)
        print("DEMO COMPLETED")
        print("="*60 + "\n")
        
        logger.info("Demo completed successfully")


# CLI Interface
if __name__ == "__main__":
    import argparse
    import json
    
    parser = argparse.ArgumentParser(description='Lambda Architecture Orchestrator')
    parser.add_argument('--init', action='store_true', help='Initialize all layers')
    parser.add_argument('--start-speed', action='store_true', help='Start speed layer')
    parser.add_argument('--process-batch', action='store_true', help='Process batch layer')
    parser.add_argument('--status', action='store_true', help='Show status')
    parser.add_argument('--demo', type=int, metavar='SECONDS', help='Run demo for N seconds')
    parser.add_argument('--query', choices=['ticker', 'comparison', 'aggregated'], help='Execute query')
    parser.add_argument('--ticker', type=str, help='Ticker symbol')
    parser.add_argument('--tickers', nargs='+', help='Multiple tickers')
    
    args = parser.parse_args()
    
    # Criar Lambda Architecture
    lambda_arch = LambdaArchitecture()
    
    if args.init:
        print("Initializing Lambda Architecture...")
        lambda_arch.initialize_batch_layer()
        print("✓ Initialized")
    
    if args.start_speed:
        print("Starting Speed Layer...")
        lambda_arch.start_speed_layer()
        print("✓ Started (running in background)")
        print("Press Ctrl+C to stop")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            lambda_arch.stop_speed_layer()
    
    if args.process_batch:
        print("Processing Batch Layer...")
        result = lambda_arch.process_batch()
        print(f"✓ Processed: {result}")
    
    if args.status:
        status = lambda_arch.get_status()
        print("Lambda Architecture Status:")
        print(json.dumps(status, indent=2))
    
    if args.demo:
        lambda_arch.demo(duration_seconds=args.demo)
    
    if args.query:
        if args.query == 'ticker' and args.ticker:
            result = lambda_arch.query('ticker', ticker=args.ticker)
            print(json.dumps(result, indent=2))
        elif args.query == 'comparison' and args.tickers:
            result = lambda_arch.query('comparison', tickers=args.tickers)
            print(json.dumps(result, indent=2))
        else:
            print("Error: Missing required arguments for query")
            parser.print_help()
