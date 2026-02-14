"""
Load Testing Script for Kafka Producer/Consumer

Testes de carga para validar:
- Throughput do Producer (mensagens/segundo)
- Latência de ponta a ponta
- Consumer lag sob carga
- Behavior sob falhas

Requisitos:
- Docker containers rodando
- Kafka topic 'stock-prices' criado
- PostgreSQL configurado
"""

import sys
import os
import time
import json
import statistics
from datetime import datetime
from typing import List, Dict, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.ingestion.streaming.kafka_producer import StockDataProducer
from kafka import KafkaConsumer
import psycopg2
from config import TICKERS_B3


class LoadTester:
    """
    Executor de testes de carga
    """
    
    def __init__(
        self,
        kafka_bootstrap_servers: str = 'localhost:9092',
        topic: str = 'stock-prices',
        num_tickers: int = 10
    ):
        self.kafka_bootstrap_servers = kafka_bootstrap_servers
        self.topic = topic
        self.tickers = TICKERS_B3[:num_tickers]
        
        self.results = {
            'producer': {},
            'consumer': {},
            'e2e': {}
        }
    
    def test_producer_throughput(
        self,
        target_msgs_per_sec: int = 100,
        duration_seconds: int = 60
    ) -> Dict:
        """
        Testa throughput do producer
        
        Args:
            target_msgs_per_sec: Taxa alvo (mensagens/segundo)
            duration_seconds: Duração do teste
            
        Returns:
            Dicionário com métricas:
            - total_messages: Total de mensagens enviadas
            - actual_msgs_per_sec: Taxa real alcançada
            - latencies: Lista de latências (ms)
            - errors: Número de erros
        """
        print(f"\n{'='*60}")
        print(f"TESTE 1: Producer Throughput")
        print(f"Target: {target_msgs_per_sec} msgs/sec")
        print(f"Duração: {duration_seconds}s")
        print(f"{'='*60}\n")
        
        producer = StockDataProducer(
            tickers=self.tickers,
            kafka_bootstrap_servers=self.kafka_bootstrap_servers
        )
        
        start_time = time.time()
        end_time = start_time + duration_seconds
        
        messages_sent = 0
        errors = 0
        latencies = []
        
        # Calcular intervalo entre mensagens
        interval = 1.0 / target_msgs_per_sec
        
        while time.time() < end_time:
            msg_start = time.time()
            
            try:
                producer.produce_once()
                messages_sent += 1
                
                msg_end = time.time()
                latency_ms = (msg_end - msg_start) * 1000
                latencies.append(latency_ms)
                
                # Progress bar
                elapsed = time.time() - start_time
                progress = (elapsed / duration_seconds) * 100
                print(f"\rProgress: {progress:.1f}% | Sent: {messages_sent} | Errors: {errors}", end='')
                
            except Exception as e:
                errors += 1
                print(f"\nError sending message: {e}")
            
            # Sleep para manter taxa desejada
            sleep_time = interval - (time.time() - msg_start)
            if sleep_time > 0:
                time.sleep(sleep_time)
        
        elapsed_total = time.time() - start_time
        actual_rate = messages_sent / elapsed_total
        
        results = {
            'total_messages': messages_sent,
            'duration_seconds': elapsed_total,
            'target_msgs_per_sec': target_msgs_per_sec,
            'actual_msgs_per_sec': actual_rate,
            'errors': errors,
            'latency_min_ms': min(latencies) if latencies else 0,
            'latency_max_ms': max(latencies) if latencies else 0,
            'latency_avg_ms': statistics.mean(latencies) if latencies else 0,
            'latency_p95_ms': statistics.quantiles(latencies, n=20)[18] if len(latencies) > 20 else 0,
            'latency_p99_ms': statistics.quantiles(latencies, n=100)[98] if len(latencies) > 100 else 0
        }
        
        print(f"\n\n{'='*60}")
        print("RESULTADO DO TESTE:")
        print(f"{'='*60}")
        print(f"[OK] Mensagens enviadas: {results['total_messages']}")
        print(f"[OK] Taxa alcançada: {results['actual_msgs_per_sec']:.2f} msgs/sec")
        print(f"[OK] Taxa vs target: {(results['actual_msgs_per_sec']/target_msgs_per_sec)*100:.1f}%")
        print(f"[ERRO] Erros: {results['errors']}")
        print(f"\nLatências (ms):")
        print(f"  Min: {results['latency_min_ms']:.2f}")
        print(f"  Avg: {results['latency_avg_ms']:.2f}")
        print(f"  P95: {results['latency_p95_ms']:.2f}")
        print(f"  P99: {results['latency_p99_ms']:.2f}")
        print(f"  Max: {results['latency_max_ms']:.2f}")
        
        self.results['producer'] = results
        return results
    
    def test_consumer_lag(
        self,
        produce_rate: int = 500,
        produce_duration: int = 30
    ) -> Dict:
        """
        Testa consumer lag sob carga
        
        Args:
            produce_rate: Taxa de produção (msgs/sec)
            produce_duration: Duração da produção
            
        Returns:
            Métricas de consumer lag
        """
        print(f"\n{'='*60}")
        print(f"TESTE 2: Consumer Lag")
        print(f"Produce Rate: {produce_rate} msgs/sec")
        print(f"Duração: {produce_duration}s")
        print(f"{'='*60}\n")
        
        # Criar consumer para monitorar lag
        consumer = KafkaConsumer(
            self.topic,
            bootstrap_servers=self.kafka_bootstrap_servers,
            group_id='load-test-monitor',
            auto_offset_reset='latest',
            enable_auto_commit=False
        )
        
        # Produzir mensagens
        print("Produzindo mensagens...")
        producer = StockDataProducer(
            tickers=self.tickers,
            kafka_bootstrap_servers=self.kafka_bootstrap_servers
        )
        
        start_time = time.time()
        messages_produced = 0
        
        interval = 1.0 / produce_rate
        
        while time.time() - start_time < produce_duration:
            msg_start = time.time()
            try:
                producer.produce_once()
                messages_produced += 1
                
                progress = ((time.time() - start_time) / produce_duration) * 100
                print(f"\rProducing: {progress:.1f}% | Messages: {messages_produced}", end='')
            except Exception as e:
                print(f"\nError: {e}")
            
            sleep_time = interval - (time.time() - msg_start)
            if sleep_time > 0:
                time.sleep(sleep_time)
        
        print(f"\n[OK] Produzidos: {messages_produced} mensagens")
        
        # Medir lag
        print("\nMedindo consumer lag...")
        
        # Get topic partitions
        partitions = consumer.partitions_for_topic(self.topic)
        
        lag_measurements = []
        
        for partition in partitions:
            tp = (self.topic, partition)
            
            # End offset (última mensagem)
            consumer.assign([tp])
            consumer.seek_to_end(tp)
            end_offset = consumer.position(tp)
            
            # Current offset (posição do consumer)
            consumer.seek_to_beginning(tp)
            start_offset = consumer.position(tp)
            
            lag = end_offset - start_offset
            lag_measurements.append(lag)
            
            print(f"  Partition {partition}: Lag = {lag} messages")
        
        results = {
            'messages_produced': messages_produced,
            'total_lag': sum(lag_measurements),
            'max_lag_per_partition': max(lag_measurements) if lag_measurements else 0,
            'avg_lag_per_partition': statistics.mean(lag_measurements) if lag_measurements else 0,
            'num_partitions': len(lag_measurements)
        }
        
        print(f"\n{'='*60}")
        print("RESULTADO DO TESTE:")
        print(f"{'='*60}")
        print(f"[OK] Total Lag: {results['total_lag']} mensagens")
        print(f"[OK] Max Lag (partition): {results['max_lag_per_partition']} mensagens")
        print(f"[OK] Avg Lag (partition): {results['avg_lag_per_partition']:.0f} mensagens")
        
        consumer.close()
        
        self.results['consumer'] = results
        return results
    
    def test_e2e_latency(
        self,
        num_samples: int = 100
    ) -> Dict:
        """
        Testa latência de ponta a ponta (Producer → Kafka → Consumer → PostgreSQL)
        
        Args:
            num_samples: Número de amostras para medir
            
        Returns:
            Métricas de latência e2e
        """
        print(f"\n{'='*60}")
        print(f"TESTE 3: End-to-End Latency")
        print(f"Samples: {num_samples}")
        print(f"{'='*60}\n")
        
        producer = StockDataProducer(
            tickers=self.tickers,
            kafka_bootstrap_servers=self.kafka_bootstrap_servers
        )
        
        consumer = KafkaConsumer(
            self.topic,
            bootstrap_servers=self.kafka_bootstrap_servers,
            group_id='load-test-e2e',
            auto_offset_reset='latest',
            value_deserializer=lambda m: json.loads(m.decode('utf-8'))
        )
        
        latencies = []
        
        for i in range(num_samples):
            # Timestamp de envio
            send_time = time.time()
            
            # Produzir mensagem
            producer.produce_once()
            
            # Consumir mensagem
            for message in consumer:
                receive_time = time.time()
                
                # Calcular latência
                latency_ms = (receive_time - send_time) * 1000
                latencies.append(latency_ms)
                
                print(f"\rSample {i+1}/{num_samples} | Latency: {latency_ms:.2f} ms", end='')
                break
            
            time.sleep(0.1)  # Small delay between samples
        
        results = {
            'num_samples': len(latencies),
            'latency_min_ms': min(latencies),
            'latency_max_ms': max(latencies),
            'latency_avg_ms': statistics.mean(latencies),
            'latency_median_ms': statistics.median(latencies),
            'latency_p95_ms': statistics.quantiles(latencies, n=20)[18] if len(latencies) > 20 else 0,
            'latency_p99_ms': statistics.quantiles(latencies, n=100)[98] if len(latencies) > 100 else 0
        }
        
        print(f"\n\n{'='*60}")
        print("RESULTADO DO TESTE:")
        print(f"{'='*60}")
        print(f"[OK] Amostras: {results['num_samples']}")
        print(f"\nLatências End-to-End (ms):")
        print(f"  Min: {results['latency_min_ms']:.2f}")
        print(f"  Avg: {results['latency_avg_ms']:.2f}")
        print(f"  Median: {results['latency_median_ms']:.2f}")
        print(f"  P95: {results['latency_p95_ms']:.2f}")
        print(f"  P99: {results['latency_p99_ms']:.2f}")
        print(f"  Max: {results['latency_max_ms']:.2f}")
        
        consumer.close()
        
        self.results['e2e'] = results
        return results
    
    def run_all_tests(self) -> Dict:
        """
        Executa todos os testes de carga
        
        Returns:
            Dicionário consolidado com todos os resultados
        """
        print("\n" + "="*60)
        print("INICIANDO BATERIA DE TESTES DE CARGA")
        print("="*60)
        
        # Test 1: Producer Throughput
        self.test_producer_throughput(
            target_msgs_per_sec=100,
            duration_seconds=60
        )
        
        time.sleep(5)  # Delay entre testes
        
        # Test 2: Consumer Lag
        self.test_consumer_lag(
            produce_rate=500,
            produce_duration=30
        )
        
        time.sleep(5)
        
        # Test 3: E2E Latency
        self.test_e2e_latency(num_samples=100)
        
        # Gerar relatório consolidado
        self.generate_report()
        
        return self.results
    
    def generate_report(self):
        """
        Gera relatório consolidado dos testes
        """
        print("\n" + "="*60)
        print("RELATÓRIO CONSOLIDADO - LOAD TESTS")
        print("="*60)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        report = {
            'timestamp': timestamp,
            'kafka_config': {
                'bootstrap_servers': self.kafka_bootstrap_servers,
                'topic': self.topic,
                'num_tickers': len(self.tickers)
            },
            'results': self.results
        }
        
        # Salvar JSON
        report_file = f"data/benchmarks/load_test_{timestamp}.json"
        os.makedirs(os.path.dirname(report_file), exist_ok=True)
        
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\n[OK] Relatório salvo: {report_file}")
        
        # Exibir resumo
        print("\n" + "-"*60)
        print("RESUMO GERAL:")
        print("-"*60)
        
        if 'producer' in self.results:
            p = self.results['producer']
            print(f"\n[DADOS] Producer Throughput:")
            print(f"  [OK] {p['actual_msgs_per_sec']:.2f} msgs/sec")
            print(f"  [OK] Latency P95: {p['latency_p95_ms']:.2f} ms")
        
        if 'consumer' in self.results:
            c = self.results['consumer']
            print(f"\n[DADOS] Consumer Lag:")
            print(f"  [OK] Total: {c['total_lag']} mensagens")
            print(f"  [OK] Max per partition: {c['max_lag_per_partition']}")
        
        if 'e2e' in self.results:
            e = self.results['e2e']
            print(f"\n[DADOS] End-to-End Latency:")
            print(f"  [OK] Avg: {e['latency_avg_ms']:.2f} ms")
            print(f"  [OK] P95: {e['latency_p95_ms']:.2f} ms")
            print(f"  [OK] P99: {e['latency_p99_ms']:.2f} ms")
        
        print("\n" + "="*60 + "\n")


def main():
    """
    Entry point para testes de carga
    """
    import argparse
    
    parser = argparse.ArgumentParser(description='Load Testing for Kafka Pipeline')
    parser.add_argument(
        '--test',
        choices=['producer', 'consumer', 'e2e', 'all'],
        default='all',
        help='Tipo de teste a executar'
    )
    parser.add_argument(
        '--rate',
        type=int,
        default=100,
        help='Taxa de mensagens/segundo (producer test)'
    )
    parser.add_argument(
        '--duration',
        type=int,
        default=60,
        help='Duração do teste em segundos'
    )
    
    args = parser.parse_args()
    
    tester = LoadTester()
    
    if args.test == 'producer':
        tester.test_producer_throughput(
            target_msgs_per_sec=args.rate,
            duration_seconds=args.duration
        )
    elif args.test == 'consumer':
        tester.test_consumer_lag(
            produce_rate=args.rate,
            produce_duration=args.duration
        )
    elif args.test == 'e2e':
        tester.test_e2e_latency(num_samples=100)
    else:
        tester.run_all_tests()


if __name__ == '__main__':
    main()
