"""
🚀 KAFKA PRODUCER - Envia dados de acoes para Kafka em tempo real

Este modulo busca dados de acoes da API Yahoo Finance e envia para Kafka.
E o "produtor" que alimenta o stream continuamente.

TOPICO KAFKA: stock-prices
FORMATO: JSON com timestamp, ticker, preco, volume, etc.
FREQUENCIA: A cada 10 segundos (configuravel)
"""

import json
import time
import logging
from datetime import datetime
from typing import List, Dict
from kafka import KafkaProducer
from kafka.errors import KafkaError
import yfinance as yf

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class StockDataProducer:
    """
    Producer Kafka que busca dados de acoes e envia para o topico.
    
    Exemplo de uso:
        producer = StockDataProducer(['PETR4.SA', 'VALE3.SA'])
        producer.start()  # Comeca a enviar dados continuamente
    """
    
    def __init__(
        self,
        tickers: List[str],
        kafka_bootstrap_servers: str = 'localhost:9092',
        topic: str = 'stock-prices',
        interval_seconds: int = 10
    ):
        """
        Args:
            tickers: Lista de simbolos de acoes
            kafka_bootstrap_servers: Endereco do Kafka broker
            topic: Nome do topico Kafka
            interval_seconds: Intervalo entre coletas
        """
        self.tickers = tickers
        self.topic = topic
        self.interval_seconds = interval_seconds
        
        # Criar producer Kafka
        self.producer = KafkaProducer(
            bootstrap_servers=kafka_bootstrap_servers,
            value_serializer=lambda v: json.dumps(v).encode('utf-8'),
            key_serializer=lambda k: k.encode('utf-8') if k else None,
            acks='all',  # Aguarda confirmacao de todos os replicas
            retries=3,   # Tenta 3 vezes se falhar
            compression_type='gzip'  # Comprime dados
        )
        
        self.messages_sent = 0
        self.errors = 0
        self.is_running = False
        
        logger.info(f"Producer criado: {kafka_bootstrap_servers} -> {topic}")
    
    def fetch_stock_data(self, ticker: str) -> Dict:
        """Busca dados de uma acao especifica"""
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period='1d', interval='1m')
            
            if hist.empty:
                logger.warning(f"Sem dados para {ticker}")
                return None
            
            # Pegar ultimo preco
            latest = hist.iloc[-1]
            info = stock.info
            
            data = {
                'ticker': ticker,
                'timestamp': datetime.now().isoformat(),
                'price': float(latest['Close']),
                'open': float(latest['Open']),
                'high': float(latest['High']),
                'low': float(latest['Low']),
                'volume': int(latest['Volume']),
                'market_cap': info.get('marketCap'),
                'currency': info.get('currency', 'BRL'),
                'exchange': info.get('exchange', 'B3'),
                'produced_at': datetime.now().isoformat()
            }
            
            return data
            
        except Exception as e:
            logger.error(f"Erro ao buscar {ticker}: {e}")
            self.errors += 1
            return None
    
    def send_message(self, ticker: str, data: Dict):
        """Envia mensagem para Kafka"""
        try:
            # Enviar para Kafka (key=ticker para particionar por acao)
            future = self.producer.send(
                self.topic,
                key=ticker,
                value=data
            )
            
            # Aguardar confirmacao (timeout 5s)
            record_metadata = future.get(timeout=5)
            
            self.messages_sent += 1
            logger.info(
                f"✓ Enviado: {ticker} ${data['price']:.2f} "
                f"(partition={record_metadata.partition}, offset={record_metadata.offset})"
            )
            
        except KafkaError as e:
            logger.error(f"Erro ao enviar {ticker}: {e}")
            self.errors += 1
    
    def produce_once(self):
        """Busca e envia dados de todas as acoes (um ciclo)"""
        start_time = time.time()
        
        for ticker in self.tickers:
            data = self.fetch_stock_data(ticker)
            if data:
                self.send_message(ticker, data)
        
        elapsed = time.time() - start_time
        logger.info(
            f"Ciclo completo: {len(self.tickers)} acoes em {elapsed:.2f}s "
            f"(total enviados: {self.messages_sent}, erros: {self.errors})"
        )
    
    def start(self):
        """Inicia producao continua (loop infinito)"""
        self.is_running = True
        logger.info(f"🚀 Producer iniciado! Enviando a cada {self.interval_seconds}s")
        
        try:
            while self.is_running:
                self.produce_once()
                time.sleep(self.interval_seconds)
                
        except KeyboardInterrupt:
            logger.info("Producer interrompido pelo usuario")
        finally:
            self.stop()
    
    def stop(self):
        """Para o producer gracefully"""
        self.is_running = False
        self.producer.flush()  # Garante que todas mensagens foram enviadas
        self.producer.close()
        logger.info(f"Producer parado. Total enviado: {self.messages_sent}")


# ===== SCRIPT DE TESTE =====

if __name__ == "__main__":
    # Acoes para monitorar
    TICKERS = [
        'PETR4.SA',  # Petrobras
        'VALE3.SA',  # Vale
        'ITUB4.SA',  # Itau
        'BBDC4.SA',  # Bradesco
        'ABEV3.SA'   # Ambev
    ]
    
    # Criar e iniciar producer
    producer = StockDataProducer(
        tickers=TICKERS,
        kafka_bootstrap_servers='localhost:9092',
        topic='stock-prices',
        interval_seconds=10
    )
    
    print("\n" + "="*70)
    print("🚀 KAFKA PRODUCER - Streaming de Acoes")
    print("="*70)
    print(f"Topico: stock-prices")
    print(f"Acoes: {', '.join(TICKERS)}")
    print(f"Intervalo: 10 segundos")
    print("\nPressione Ctrl+C para parar")
    print("="*70 + "\n")
    
    # Iniciar (roda ate Ctrl+C)
    producer.start()
