"""
🔥 STREAMING PIPELINE - Ingestao em Tempo Real

Este modulo implementa ingestao CONTINUA de dados (a cada 10 segundos),
diferente do batch que roda 1x por dia.

DIFERENCA BATCH vs STREAMING:
- Batch: Processa tudo de uma vez (Ex: 1x por dia as 18h)
- Streaming: Processa continuamente (Ex: a cada 10 segundos)

CASO DE USO:
- Monitorar precos de acoes em tempo real
- Detectar anomalias rapidamente (< 30s)
- Alertas imediatos quando preco varia +5%

METRICAS IMPORTANTES:
- Latencia: tempo da extracao ate disponivel no dashboard
- Throughput: quantos registros/segundo consegue processar
- Disponibilidade: % de tempo que o sistema esta rodando
"""

import time
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Callable
from dataclasses import dataclass, field
import pandas as pd
from pathlib import Path
import yfinance as yf
from threading import Thread, Event
import queue

logger = logging.getLogger(__name__)


@dataclass
class StreamMetrics:
    """Metricas de performance do streaming"""
    records_processed: int = 0
    batches_processed: int = 0
    total_latency_ms: float = 0.0
    errors_count: int = 0
    start_time: datetime = field(default_factory=datetime.now)
    last_batch_time: Optional[datetime] = None
    
    @property
    def avg_latency_ms(self) -> float:
        """Latencia media em milissegundos"""
        if self.batches_processed == 0:
            return 0.0
        return self.total_latency_ms / self.batches_processed
    
    @property
    def throughput_per_second(self) -> float:
        """Registros processados por segundo"""
        elapsed = (datetime.now() - self.start_time).total_seconds()
        if elapsed == 0:
            return 0.0
        return self.records_processed / elapsed
    
    @property
    def uptime_seconds(self) -> float:
        """Tempo total de execucao em segundos"""
        return (datetime.now() - self.start_time).total_seconds()
    
    def to_dict(self) -> Dict:
        """Converte metricas para dicionario"""
        return {
            'records_processed': self.records_processed,
            'batches_processed': self.batches_processed,
            'avg_latency_ms': round(self.avg_latency_ms, 2),
            'throughput_per_sec': round(self.throughput_per_second, 2),
            'errors_count': self.errors_count,
            'uptime_seconds': round(self.uptime_seconds, 2),
            'last_batch_time': self.last_batch_time.isoformat() if self.last_batch_time else None
        }


class StreamingPipeline:
    """
    Pipeline de ingestao continua (streaming) de dados de acoes.
    
    Caracteristicas:
    - Polling a cada 10 segundos (configuravel)
    - Processamento micro-batch
    - Metricas de latencia em tempo real
    - Deteccao de anomalias (variacao brusca de preco)
    - Graceful shutdown (para quando requisitado sem perder dados)
    
    Exemplo de uso:
        pipeline = StreamingPipeline(['PETR4.SA', 'VALE3.SA'], interval_seconds=10)
        pipeline.start()  # Comeca a processar
        time.sleep(60)    # Roda por 1 minuto
        pipeline.stop()   # Para gracefully
    """
    
    def __init__(
        self,
        tickers: List[str],
        interval_seconds: int = 10,
        output_dir: str = 'data/streaming',
        anomaly_threshold: float = 0.05,  # 5% de variacao
        callback: Optional[Callable] = None
    ):
        """
        Args:
            tickers: Lista de simbolos de acoes (ex: ['PETR4.SA', 'VALE3.SA'])
            interval_seconds: Intervalo entre coletas (padrao: 10s)
            output_dir: Diretorio para salvar dados
            anomaly_threshold: Limite para detectar anomalia (ex: 0.05 = 5%)
            callback: Funcao chamada a cada batch processado
        """
        self.tickers = tickers
        self.interval_seconds = interval_seconds
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.anomaly_threshold = anomaly_threshold
        self.callback = callback
        
        self.metrics = StreamMetrics()
        self.is_running = False
        self.should_stop = Event()
        self.worker_thread = None
        self.last_prices = {}  # Cache de ultimos precos
        self.data_queue = queue.Queue()
        
        logger.info(f"Streaming Pipeline inicializado: {tickers}")
        logger.info(f"Intervalo: {interval_seconds}s | Output: {output_dir}")
    
    def fetch_realtime_data(self) -> pd.DataFrame:
        """
        Busca dados em tempo real das acoes.
        
        Returns:
            DataFrame com colunas: ticker, timestamp, price, volume, change_pct
        """
        batch_start = time.time()
        records = []
        
        for ticker in self.tickers:
            try:
                # Buscar dados mais recentes (ultimos 2 dias para ter comparacao)
                stock = yf.Ticker(ticker)
                hist = stock.history(period='2d', interval='1m')
                
                if hist.empty:
                    logger.warning(f"Sem dados para {ticker}")
                    continue
                
                # Pegar ultimo preco
                latest = hist.iloc[-1]
                current_price = latest['Close']
                current_volume = latest['Volume']
                timestamp = hist.index[-1]
                
                # Calcular variacao percentual
                if ticker in self.last_prices:
                    old_price = self.last_prices[ticker]
                    change_pct = ((current_price - old_price) / old_price) * 100
                else:
                    change_pct = 0.0
                
                # Atualizar cache
                self.last_prices[ticker] = current_price
                
                # Detectar anomalia
                is_anomaly = abs(change_pct) > (self.anomaly_threshold * 100)
                
                record = {
                    'ticker': ticker,
                    'timestamp': timestamp,
                    'price': current_price,
                    'volume': current_volume,
                    'change_pct': change_pct,
                    'is_anomaly': is_anomaly,
                    'extracted_at': datetime.now()
                }
                
                records.append(record)
                
                if is_anomaly:
                    logger.warning(f"🚨 ANOMALIA: {ticker} variou {change_pct:.2f}% em {self.interval_seconds}s")
                
            except Exception as e:
                logger.error(f"Erro ao buscar {ticker}: {e}")
                self.metrics.errors_count += 1
        
        # Calcular latencia deste batch
        batch_latency_ms = (time.time() - batch_start) * 1000
        self.metrics.total_latency_ms += batch_latency_ms
        self.metrics.batches_processed += 1
        self.metrics.last_batch_time = datetime.now()
        
        df = pd.DataFrame(records)
        if not df.empty:
            self.metrics.records_processed += len(df)
            logger.info(f"Batch processado: {len(df)} registros em {batch_latency_ms:.0f}ms")
        
        return df
    
    def save_batch(self, df: pd.DataFrame):
        """Salva batch em arquivo CSV (append mode)"""
        if df.empty:
            return
        
        # Nome do arquivo com data/hora
        filename = f"stream_{datetime.now().strftime('%Y%m%d')}.csv"
        filepath = self.output_dir / filename
        
        # Append no arquivo existente ou criar novo
        mode = 'a' if filepath.exists() else 'w'
        header = not filepath.exists()
        
        df.to_csv(filepath, mode=mode, header=header, index=False)
        logger.debug(f"Batch salvo em {filepath}")
    
    def process_batch(self, df: pd.DataFrame):
        """
        Processa um batch de dados.
        
        Aqui voce pode adicionar:
        - Transformacoes
        - Validacoes
        - Agregacoes
        - Envio para dashboard em tempo real
        """
        if df.empty:
            return
        
        # Salvar dados
        self.save_batch(df)
        
        # Callback customizado (ex: atualizar dashboard)
        if self.callback:
            try:
                self.callback(df, self.metrics.to_dict())
            except Exception as e:
                logger.error(f"Erro no callback: {e}")
        
        # Colocar na fila para consumo externo
        self.data_queue.put(df)
    
    def _worker_loop(self):
        """Loop principal do worker que processa batches continuamente"""
        logger.info("🚀 Streaming worker iniciado!")
        
        while not self.should_stop.is_set():
            try:
                # Buscar dados
                df = self.fetch_realtime_data()
                
                # Processar batch
                self.process_batch(df)
                
                # Log de metricas a cada 10 batches
                if self.metrics.batches_processed % 10 == 0:
                    metrics = self.metrics.to_dict()
                    logger.info(f"📊 Metricas: {metrics}")
                
                # Aguardar proximo intervalo
                self.should_stop.wait(self.interval_seconds)
                
            except Exception as e:
                logger.error(f"Erro no worker loop: {e}", exc_info=True)
                self.metrics.errors_count += 1
                # Aguardar um pouco antes de tentar novamente
                time.sleep(5)
        
        logger.info("Streaming worker finalizado.")
    
    def start(self):
        """Inicia o streaming pipeline (modo assincrono)"""
        if self.is_running:
            logger.warning("Pipeline ja esta rodando!")
            return
        
        self.is_running = True
        self.should_stop.clear()
        self.metrics = StreamMetrics()  # Reset metricas
        
        # Iniciar thread worker
        self.worker_thread = Thread(target=self._worker_loop, daemon=True)
        self.worker_thread.start()
        
        logger.info(f"✅ Streaming iniciado! Processando a cada {self.interval_seconds}s")
    
    def stop(self):
        """Para o streaming pipeline gracefully"""
        if not self.is_running:
            logger.warning("Pipeline nao esta rodando!")
            return
        
        logger.info("Parando streaming pipeline...")
        self.should_stop.set()
        
        # Aguardar thread finalizar (timeout de 30s)
        if self.worker_thread:
            self.worker_thread.join(timeout=30)
        
        self.is_running = False
        logger.info("Streaming pipeline parado.")
        
        # Log final de metricas
        final_metrics = self.metrics.to_dict()
        logger.info(f"📊 Metricas finais: {final_metrics}")
    
    def get_metrics(self) -> Dict:
        """Retorna metricas atuais"""
        return self.metrics.to_dict()
    
    def get_latest_data(self, timeout: float = 1.0) -> Optional[pd.DataFrame]:
        """
        Obtem o ultimo batch processado (bloqueante).
        
        Args:
            timeout: Tempo maximo de espera em segundos
            
        Returns:
            DataFrame com dados ou None se timeout
        """
        try:
            return self.data_queue.get(timeout=timeout)
        except queue.Empty:
            return None


# ===== FUNCOES UTILITARIAS =====

def compare_batch_vs_streaming():
    """
    Demonstra a diferenca entre processamento batch e streaming.
    
    BATCH (tradicional):
    - Processa tudo de uma vez
    - Alta latencia (espera acumular dados)
    - Menor custo computacional
    - Exemplo: ETL diario as 2h da manha
    
    STREAMING (tempo real):
    - Processa continuamente em micro-batches
    - Baixa latencia (dados disponiveis em segundos)
    - Maior custo computacional
    - Exemplo: Alertas de fraude, monitoring
    """
    print("\n" + "="*70)
    print("📊 COMPARACAO: BATCH vs STREAMING")
    print("="*70)
    
    comparison = pd.DataFrame({
        'Caracteristica': [
            'Latencia',
            'Throughput',
            'Custo',
            'Complexidade',
            'Caso de Uso',
            'Freshness dos Dados',
            'Tolerancia a Falhas'
        ],
        'Batch (Diario)': [
            '24 horas',
            'Alto (processa tudo)',
            'Baixo (1x por dia)',
            'Simples',
            'Relatorios, BI',
            'Ate 24h desatualizado',
            'Facil (reprocessar)'
        ],
        'Streaming (10s)': [
            '< 30 segundos',
            'Medio (micro-batches)',
            'Medio (sempre rodando)',
            'Moderada',
            'Alertas, Monitoramento',
            'Sempre atualizado',
            'Complexo (checkpoints)'
        ]
    })
    
    print(comparison.to_string(index=False))
    print("\n" + "="*70)
    
    return comparison


def benchmark_latency(tickers: List[str], duration_seconds: int = 60) -> Dict:
    """
    Realiza benchmark de latencia do streaming pipeline.
    
    Args:
        tickers: Lista de acoes para monitorar
        duration_seconds: Duracao do teste em segundos
        
    Returns:
        Dicionario com metricas de performance
    """
    print(f"\n🏁 Iniciando benchmark de latencia ({duration_seconds}s)...")
    print(f"Tickers: {tickers}")
    
    # Criar pipeline
    pipeline = StreamingPipeline(
        tickers=tickers,
        interval_seconds=10,
        output_dir='data/benchmark'
    )
    
    # Iniciar
    pipeline.start()
    
    # Aguardar duracao do teste
    time.sleep(duration_seconds)
    
    # Parar
    pipeline.stop()
    
    # Coletar metricas
    metrics = pipeline.get_metrics()
    
    print(f"\n✅ Benchmark concluido!")
    print(f"   - Registros processados: {metrics['records_processed']}")
    print(f"   - Batches processados: {metrics['batches_processed']}")
    print(f"   - Latencia media: {metrics['avg_latency_ms']:.2f}ms")
    print(f"   - Throughput: {metrics['throughput_per_sec']:.2f} registros/s")
    print(f"   - Erros: {metrics['errors_count']}")
    
    # Validar SLA (latencia < 30s)
    if metrics['avg_latency_ms'] < 30000:
        print(f"   ✅ SLA ATENDIDO: Latencia {metrics['avg_latency_ms']:.0f}ms < 30s")
    else:
        print(f"   ❌ SLA VIOLADO: Latencia {metrics['avg_latency_ms']:.0f}ms > 30s")
    
    return metrics


# ===== EXEMPLO DE USO =====

if __name__ == "__main__":
    # Configurar logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Demonstrar diferenca batch vs streaming
    compare_batch_vs_streaming()
    
    # Tickers para monitorar
    TICKERS = ['PETR4.SA', 'VALE3.SA', 'ITUB4.SA']
    
    # Benchmark de latencia (1 minuto)
    print("\n" + "="*70)
    metrics = benchmark_latency(TICKERS, duration_seconds=60)
    
    print("\n" + "="*70)
    print("✨ Para usar em producao:")
    print("   pipeline = StreamingPipeline(['PETR4.SA'], interval_seconds=10)")
    print("   pipeline.start()")
    print("   # ... deixar rodando ...")
    print("   pipeline.stop()")
    print("="*70)
