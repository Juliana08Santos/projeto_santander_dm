"""
Produtor Kafka - Envia dados de ações para streaming em tempo real

Coleta dados da B3 via Yahoo Finance e publica no Kafka.
Funciona continuamente enviando atualizações das cotações.

Tópico: stock-prices
Formato: JSON
Intervalo padrão: 10 segundos
"""

import json
import time
import logging
import os
from datetime import datetime
from typing import List, Dict
from kafka import KafkaProducer
from kafka.errors import KafkaError
import yfinance as yf
from minio import Minio
import io

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class StockDataProducer:
    """
    Produtor de dados de ações para Kafka.
    
    Exemplo:
        produtor = StockDataProducer(['PETR4.SA', 'VALE3.SA'])
        produtor.start()
    """
    
    def __init__(
        self,
        tickers: List[str],
        servidores_kafka: str = None,
        topico: str = 'stock-prices',
        intervalo_segundos: int = 10,
        endpoint_minio: str = None,
        chave_acesso_minio: str = None,
        chave_secreta_minio: str = None,
        bucket_minio: str = None
    ):
        # Configurações básicas
        self.tickers = tickers
        self.topico = topico
        self.intervalo = intervalo_segundos
        self.mensagens_enviadas = 0
        self.erros_count = 0
        self.rodando = False
        self.caminho_local = 'local_data/'
        os.makedirs(self.caminho_local, exist_ok=True)
        
        # Carrega configurações de variáveis de ambiente (segurança)
        servidores_kafka = servidores_kafka or os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092')
        endpoint_minio = endpoint_minio or os.getenv('MINIO_ENDPOINT', 'localhost:9000')
        chave_acesso_minio = chave_acesso_minio or os.getenv('MINIO_ACCESS_KEY', 'minioadmin')
        chave_secreta_minio = chave_secreta_minio or os.getenv('MINIO_SECRET_KEY', 'minioadmin')
        bucket_minio = bucket_minio or os.getenv('MINIO_BUCKET', 'cloud')
        
        # Inicializa produtor Kafka
        self.produtor_kafka = KafkaProducer(
            bootstrap_servers=servidores_kafka,
            value_serializer=lambda v: json.dumps(v).encode('utf-8'),
            key_serializer=lambda k: k.encode('utf-8') if k else None,
            acks='all',
            retries=3,
            compression_type='gzip'
        )
        
        # Inicializa cliente MinIO para backup em cloud
        try:
            self.cliente_minio = Minio(
                endpoint_minio,
                access_key=chave_acesso_minio,
                secret_key=chave_secreta_minio,
                secure=False
            )
            self.minio_bucket = minio_bucket
            # Criar bucket se nao existir
            if not self.cliente_minio.bucket_exists(bucket_minio):
                self.cliente_minio.make_bucket(bucket_minio)
                logger.info(f"Bucket {bucket_minio} criado no MinIO")
        except Exception as e:
            logger.warning(f"MinIO nao disponivel: {e}. Salvando apenas localmente.")
            self.cliente_minio = None
    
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
                'market_cap': info.get('marketCap', 0),
                'company_name': info.get('longName', ticker)
            }
            return data
            
        except Exception as e:
            logger.error(f"Erro ao buscar dados de {ticker}: {e}")
            return None
    
    def send_message(self, ticker: str, data: Dict):
        """Envia mensagem para Kafka"""
        try:
            future = self.produtor_kafka.send(self.topico, key=ticker, value=data)
            record_metadata = future.get(timeout=5)
            self.mensagens_enviadas += 1
            logger.info(
                f" Enviado: {ticker} ${data['price']:.2f} "
                f"(partition={record_metadata.partition}, offset={record_metadata.offset})"
            )
            # Salvar localmente e no MinIO
            self.save_to_local(ticker, data)
            self.save_to_minio(ticker, data)
            
        except KafkaError as e:
            logger.error(f"Erro ao enviar {ticker}: {e}")
            self.erros_count += 1
        except Exception as e:
            logger.error(f"Erro geral ao enviar/salvar {ticker}: {e}")
            self.erros_count += 1
    
    def save_to_local(self, ticker: str, data: Dict):
        """Salva dados localmente em formato JSON"""
        try:
            timestamp = data.get('timestamp', datetime.now().isoformat()).replace(':', '-')
            file_name = f"{self.caminho_local}{ticker}_{timestamp}.json"
            with open(file_name, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.debug(f" Salvo localmente: {file_name}")
        except Exception as e:
            logger.error(f"Erro ao salvar localmente: {e}")
    
    def save_to_minio(self, ticker: str, data: Dict):
        """Salva dados no MinIO (S3-compatible storage)"""
        if not self.cliente_minio:
            return
        try:
            timestamp = data.get('timestamp', datetime.now().isoformat()).replace(':', '-')
            object_name = f"raw/{ticker}_{timestamp}.json"
            data_bytes = json.dumps(data, ensure_ascii=False).encode('utf-8')
            self.cliente_minio.put_object(
                self.bucket_minio,
                object_name,
                io.BytesIO(data_bytes),
                length=len(data_bytes),
                content_type='application/json'
            )
            logger.debug(f" Salvo no MinIO: {object_name}")
        except Exception as e:
            logger.error(f"Erro ao salvar no MinIO: {e}")
    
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
            f"(total enviados: {self.mensagens_enviadas}, erros: {self.erros_count})"
        )
    
    def start(self):
        """Inicia producao continua (loop infinito)"""
        self.rodando = True
        logger.info(f"[EXECUCAO] Producer iniciado! Enviando a cada {self.intervalo}s")
        
        try:
            while self.rodando:
                self.produce_once()
                time.sleep(self.intervalo)
                
        except KeyboardInterrupt:
            logger.info("Producer interrompido pelo usuario")
        finally:
            self.stop()
    
    def stop(self):
        """Para o producer gracefully"""
        self.rodando = False
        self.produtor_kafka.flush()  # Garante que todas mensagens foram enviadas
        self.produtor_kafka.close()
        logger.info(f"Producer parado. Total enviado: {self.mensagens_enviadas}")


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
    print("[EXECUCAO] KAFKA PRODUCER - Streaming de Acoes")
    print("="*70)
    print(f"Topico: stock-prices")
    print(f"Acoes: {', '.join(TICKERS)}")
    print(f"Intervalo: 10 segundos")
    print("\nPressione Ctrl+C para parar")
    print("="*70 + "\n")
    
    # Iniciar (roda ate Ctrl+C)
    producer.start()

