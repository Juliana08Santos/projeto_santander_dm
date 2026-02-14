"""
 KAFKA CONSUMER - Consome dados de acoes do Kafka em tempo real

Este modulo le mensagens do Kafka e processa em tempo real,
aplicando transformacoes e salvando nas camadas Bronze/Silver/Gold.

TOPICO KAFKA: stock-prices
CONSUMER GROUP: stock-consumer-group
PROCESSAMENTO: Micro-batch com janela de 5 segundos
ARMAZENAMENTO: CSV (local) + PostgreSQL (consultas)
"""

import json
import logging
from datetime import datetime
from typing import List, Dict, Callable
from kafka import KafkaConsumer
from kafka.errors import KafkaError
import pandas as pd
from pathlib import Path

# Importar módulo de banco de dados
try:
    from src.storage.database_manager import PostgreSQLManager
    DB_AVAILABLE = True
except ImportError:
    logger.warning(" Módulo database não disponível. Salvando apenas em arquivos.")
    DB_AVAILABLE = False

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class StockDataConsumer:
    """
    Consumer Kafka que processa dados de acoes em tempo real.
    
    Funcionalidades:
    - Consome mensagens do topico stock-prices
    - Processa em micro-batches
    - Salva em camadas Bronze/Silver/Gold
    - Detecta anomalias (variacao brusca de preco)
    - Expoe metricas de processamento
    
    Exemplo de uso:
        consumer = StockDataConsumer()
        consumer.start()  # Comeca a processar
    """
    
    def __init__(
        self,
        kafka_bootstrap_servers: str = 'localhost:9092',
        topic: str = 'stock-prices',
        group_id: str = 'stock-consumer-group',
        output_dir: str = 'data/streaming',
        batch_size: int = 10,
        callback: Callable = None,
        enable_database: bool = True
    ):
        """
        Args:
            kafka_bootstrap_servers: Endereco do Kafka broker
            topic: Nome do topico para consumir
            group_id: ID do consumer group
            output_dir: Diretorio para salvar dados processados
            batch_size: Tamanho do micro-batch
            callback: Funcao chamada a cada batch processado
            enable_database: Se True, salva no PostgreSQL além dos arquivos
        """
        self.topic = topic
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.batch_size = batch_size
        self.callback = callback
        self.enable_database = enable_database and DB_AVAILABLE
        
        # Inicializar banco de dados
        self.db = None
        if self.enable_database:
            try:
                self.db = PostgreSQLManager()
                logger.info(" Conexão PostgreSQL estabelecida")
            except Exception as e:
                logger.warning(f" PostgreSQL não disponível: {e}. Salvando apenas em arquivos.")
                self.db = None
        
        # Criar consumer Kafka
        self.consumer = KafkaConsumer(
            topic,
            bootstrap_servers=kafka_bootstrap_servers,
            group_id=group_id,
            auto_offset_reset='latest',  # Comeca do mais recente
            enable_auto_commit=True,
            auto_commit_interval_ms=1000,
            value_deserializer=lambda m: json.loads(m.decode('utf-8')),
            key_deserializer=lambda k: k.decode('utf-8') if k else None
        )
        
        self.messages_consumed = 0
        self.batches_processed = 0
        self.anomalies_detected = 0
        self.is_running = False
        self.last_prices = {}  # Cache para detectar anomalias
        
        logger.info(f"Consumer criado: {topic} (group: {group_id})")
    
    def process_message(self, message) -> Dict:
        """Processa uma mensagem individual"""
        data = message.value
        ticker = data['ticker']
        current_price = data['price']
        
        # Detectar anomalia (variacao > 5% em 10s)
        is_anomaly = False
        change_pct = 0.0
        
        if ticker in self.last_prices:
            last_price = self.last_prices[ticker]
            change_pct = ((current_price - last_price) / last_price) * 100
            
            if abs(change_pct) > 5.0:
                is_anomaly = True
                self.anomalies_detected += 1
                logger.warning(
                    f" ANOMALIA: {ticker} variou {change_pct:+.2f}% "
                    f"({last_price:.2f} -> {current_price:.2f})"
                )
        
        # Atualizar cache
        self.last_prices[ticker] = current_price
        
        # Adicionar metadados de processamento
        processed_data = {
            **data,
            'is_anomaly': is_anomaly,
            'change_pct': change_pct,
            'consumed_at': datetime.now().isoformat(),
            'kafka_partition': message.partition,
            'kafka_offset': message.offset
        }
        
        return processed_data
    
    def process_batch(self, batch: List[Dict]):
        """Processa um micro-batch de mensagens"""
        if not batch:
            return
        
        df = pd.DataFrame(batch)
        
        # Salvar camada BRONZE (dados brutos)
        bronze_file = self.output_dir / 'bronze' / f"stock_prices_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        bronze_file.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(bronze_file, index=False)
        
        # Camada SILVER (limpeza e transformacoes)
        df_silver = df.copy()
        df_silver['timestamp'] = pd.to_datetime(df_silver['timestamp'])
        df_silver = df_silver.dropna()  # Remove nulls
        df_silver = df_silver.drop_duplicates(subset=['ticker', 'timestamp'])  # Remove duplicatas
        
        silver_file = self.output_dir / 'silver' / f"stock_prices_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        silver_file.parent.mkdir(parents=True, exist_ok=True)
        df_silver.to_csv(silver_file, index=False)
        
        # Camada GOLD (agregacoes e metricas)
        df_gold = df_silver.groupby('ticker').agg({
            'price': ['min', 'max', 'mean'],
            'volume': 'sum',
            'is_anomaly': 'sum'
        }).reset_index()
        df_gold.columns = ['ticker', 'price_min', 'price_max', 'price_avg', 'volume_total', 'anomalies_count']
        df_gold['processed_time'] = datetime.now()
        
        gold_file = self.output_dir / 'gold' / f"stock_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        gold_file.parent.mkdir(parents=True, exist_ok=True)
        df_gold.to_csv(gold_file, index=False)
        
        # Salvar camada GOLD no PostgreSQL (se disponível)
        if self.db:
            try:
                # Salvar dados brutos (Silver) no banco
                self.db.insert_stock_prices(df_silver)
                
                # Refresh views materializadas a cada 10 batches
                if self.batches_processed % 10 == 0:
                    self.db.refresh_materialized_views()
                    
            except Exception as e:
                logger.error(f" Erro ao salvar no PostgreSQL: {e}")
        
        self.batches_processed += 1
        
        logger.info(
            f" Batch processado: {len(batch)} mensagens "
            f"(Bronze/Silver/Gold salvos{' + DB' if self.db else ''} | "
            f"Total: {self.messages_consumed} msgs, {self.anomalies_detected} anomalias)"
        )
        
        # Callback customizado (ex: atualizar dashboard)
        if self.callback:
            self.callback(df_gold, {
                'messages_consumed': self.messages_consumed,
                'batches_processed': self.batches_processed,
                'anomalies_detected': self.anomalies_detected
            })
    
    def start(self):
        """Inicia consumo continuo (loop infinito)"""
        self.is_running = True
        logger.info(f" Consumer iniciado! Processando micro-batches de {self.batch_size}")
        
        batch = []
        
        try:
            for message in self.consumer:
                if not self.is_running:
                    break
                
                # Processar mensagem
                processed = self.process_message(message)
                batch.append(processed)
                self.messages_consumed += 1
                
                # Processar batch quando atingir tamanho
                if len(batch) >= self.batch_size:
                    self.process_batch(batch)
                    batch = []
        
        # Fechar conexão com banco
        if self.db:
            # Refresh final das views
            try:
                self.db.refresh_materialized_views()
            except:
                pass
            self.db.close()
        
                
        except KeyboardInterrupt:
            logger.info("Consumer interrompido pelo usuario")
        finally:
            # Processar batch final
            if batch:
                self.process_batch(batch)
            self.stop()
    
    def stop(self):
        """Para o consumer gracefully"""
        self.is_running = False
        self.consumer.close()
        logger.info(
            f"Consumer parado. Total consumido: {self.messages_consumed} msgs, "
            f"{self.batches_processed} batches, {self.anomalies_detected} anomalias"
        )


# ===== SCRIPT DE TESTE =====

if __name__ == "__main__":
    print("\n" + "="*70)
    print(" KAFKA CONSUMER - Processamento Streaming")
    print("="*70)
    print("Topico: stock-prices")
    print("Consumer Group: stock-consumer-group")
    print("Processamento: Micro-batches de 10 mensagens")
    print("Camadas: Bronze -> Silver -> Gold")
    print("\nPressione Ctrl+C para parar")
    print("="*70 + "\n")
    
    # Criar e iniciar consumer
    consumer = StockDataConsumer(
        kafka_bootstrap_servers='localhost:9092',
        topic='stock-prices',
        group_id='stock-consumer-group',
        output_dir='data/streaming',
        batch_size=10
    )
    
    # Iniciar (roda ate Ctrl+C)
    consumer.start()
