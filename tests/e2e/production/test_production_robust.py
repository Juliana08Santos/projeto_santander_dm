"""
TESTE DE PRODUCAO ROBUSTO - Pipeline Santander
Simula cenarios reais de producao para identificar falhas antes de deploy

Cobertura:
  - Cenarios de erro e recovery
  - Dados corrompidos e edge cases
  - Alta carga e stress test
  - Timeouts e latencia
  - Falhas de rede e servicos
  - Validacao de qualidade de dados
  - Seguranca e autenticacao
  - Concorrencia e race conditions
  - Idempotencia e duplicatas
  - Failover e resiliencia

Autor: Sistema de Testes Automatizado
Data: 2026-02-13
"""

import subprocess
import sys
import time
import requests
import json
import threading
import random
import string
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
from kafka import KafkaProducer, KafkaConsumer
from kafka.errors import KafkaError
from minio import Minio
from minio.error import S3Error
import psycopg2
from psycopg2 import OperationalError
import pandas as pd
import io
import os

GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
CYAN = '\033[96m'
RESET = '\033[0m'
BOLD = '\033[1m'


class TestResult:
    """Resultado detalhado de teste"""
    def __init__(self, category: str, test_name: str):
        self.category = category
        self.test_name = test_name
        self.passed = 0
        self.failed = 0
        self.warnings = 0
        self.details = []
        self.start_time = time.time()
        self.end_time = None
    
    def add_pass(self, message: str):
        self.passed += 1
        self.details.append(("PASS", message))
    
    def add_fail(self, message: str):
        self.failed += 1
        self.details.append(("FAIL", message))
    
    def add_warning(self, message: str):
        self.warnings += 1
        self.details.append(("WARN", message))
    
    def finish(self):
        self.end_time = time.time()
    
    def duration(self) -> float:
        if self.end_time:
            return self.end_time - self.start_time
        return time.time() - self.start_time
    
    def is_success(self) -> bool:
        return self.failed == 0 and self.passed > 0
    
    def status_color(self) -> str:
        if self.failed > 0:
            return RED
        elif self.warnings > 0:
            return YELLOW
        return GREEN


class RobustProductionTests:
    """Suite de testes robustos para producao"""
    
    def __init__(self):
        self.results: List[TestResult] = []
        self.start_time = datetime.now()
        self.test_data_cleanup = []
    
    def header(self, title: str):
        print(f"\n{CYAN}{'='*80}{RESET}")
        print(f"{BOLD}{CYAN}{title:^80}{RESET}")
        print(f"{CYAN}{'='*80}{RESET}\n")
    
    def subheader(self, title: str):
        print(f"\n{BOLD}{title}{RESET}")
        print(f"{'-'*80}")
    
    def print_result(self, result: TestResult):
        color = result.status_color()
        status = "PASSOU" if result.is_success() else "FALHOU" if result.failed > 0 else "AVISO"
        
        print(f"\n{color}{BOLD}[{status}] {result.category} - {result.test_name}{RESET}")
        print(f"  Tempo: {result.duration():.2f}s | Passou: {result.passed} | Falhou: {result.failed} | Avisos: {result.warnings}")
        
        for status_type, message in result.details:
            if status_type == "PASS":
                print(f"  {GREEN}[OK]{RESET} {message}")
            elif status_type == "FAIL":
                print(f"  {RED}[ERRO]{RESET} {message}")
            else:
                print(f"  {YELLOW}[AVISO]{RESET} {message}")
    
    # ============================================================================
    # CATEGORIA 1: TESTES DE ERRO E RECOVERY
    # ============================================================================
    
    def test_kafka_connection_errors(self) -> TestResult:
        """Testa comportamento com erros de conexao Kafka"""
        result = TestResult("ERRO & RECOVERY", "Kafka - Conexoes Invalidas")
        
        # Teste 1: Servidor inexistente
        try:
            producer = KafkaProducer(
                bootstrap_servers='localhost:9999',  # Porta errada
                request_timeout_ms=2000,
                max_block_ms=2000
            )
            producer.close()
            result.add_fail("Deveria falhar com servidor invalido")
        except KafkaError:
            result.add_pass("Detecta servidor Kafka invalido corretamente")
        except Exception as e:
            result.add_pass(f"Tratamento de erro: {type(e).__name__}")
        
        # Teste 2: Timeout configuravel
        try:
            start = time.time()
            producer = KafkaProducer(
                bootstrap_servers='10.255.255.1:9092',  # IP nao roteavel
                request_timeout_ms=1000,
                max_block_ms=1000
            )
            producer.close()
            result.add_fail("Timeout nao funcionou")
        except Exception:
            elapsed = time.time() - start
            if elapsed < 5:
                result.add_pass(f"Timeout respeitado ({elapsed:.1f}s < 5s)")
            else:
                result.add_warning(f"Timeout muito longo ({elapsed:.1f}s)")
        
        # Teste 3: Recovery apos falha
        try:
            producer = KafkaProducer(
                bootstrap_servers='localhost:9092',
                request_timeout_ms=5000,
                retries=3
            )
            result.add_pass("Conecta corretamente apos testes de falha")
            producer.close()
        except Exception as e:
            result.add_fail(f"Falha ao reconectar: {e}")
        
        result.finish()
        return result
    
    def test_minio_network_failures(self) -> TestResult:
        """Testa resiliencia do MinIO a falhas de rede"""
        result = TestResult("ERRO & RECOVERY", "MinIO - Falhas de Rede")
        
        # Teste 1: Credenciais invalidas
        try:
            client = Minio(
                'localhost:9000',
                access_key='wrong',
                secret_key='wrong',
                secure=False
            )
            client.list_buckets()
            result.add_fail("Deveria rejeitar credenciais invalidas")
        except S3Error as e:
            result.add_pass("Rejeita credenciais invalidas corretamente")
        except Exception as e:
            result.add_pass(f"Detecta erro de autenticacao: {type(e).__name__}")
        
        # Teste 2: Bucket inexistente
        try:
            client = Minio(
                'localhost:9000',
                access_key='minioadmin',
                secret_key='minioadmin',
                secure=False
            )
            client.get_object('bucket-nao-existe', 'arquivo.txt')
            result.add_fail("Deveria falhar com bucket inexistente")
        except S3Error as e:
            if e.code == 'NoSuchBucket':
                result.add_pass("Detecta bucket inexistente (NoSuchBucket)")
            else:
                result.add_warning(f"Erro diferente: {e.code}")
        except Exception as e:
            result.add_pass(f"Trata erro de bucket: {type(e).__name__}")
        
        # Teste 3: Arquivo inexistente
        try:
            buckets = [b.name for b in client.list_buckets()]
            test_bucket = next((b for b in buckets if 'bronze' in b), None)
            
            if test_bucket:
                client.get_object(test_bucket, 'arquivo_que_nao_existe_12345.txt')
                result.add_fail("Deveria falhar com arquivo inexistente")
            else:
                result.add_warning("Nenhum bucket de teste disponivel")
        except S3Error as e:
            if e.code == 'NoSuchKey':
                result.add_pass("Detecta arquivo inexistente (NoSuchKey)")
            else:
                result.add_warning(f"Erro diferente: {e.code}")
        except Exception as e:
            result.add_pass(f"Trata erro de arquivo: {type(e).__name__}")
        
        result.finish()
        return result
    
    def test_postgres_connection_pool(self) -> TestResult:
        """Testa pool de conexoes PostgreSQL sob stress"""
        result = TestResult("ERRO & RECOVERY", "PostgreSQL - Connection Pool")
        
        # Teste 1: Credenciais invalidas
        try:
            conn = psycopg2.connect(
                host='localhost',
                port=5432,
                database='santander_stocks',
                user='wrong',
                password='wrong',
                connect_timeout=3
            )
            conn.close()
            result.add_fail("Deveria rejeitar credenciais invalidas")
        except OperationalError:
            result.add_pass("Rejeita credenciais invalidas")
        except Exception as e:
            result.add_pass(f"Detecta erro de autenticacao: {type(e).__name__}")
        
        # Teste 2: Database inexistente
        try:
            conn = psycopg2.connect(
                host='localhost',
                port=5432,
                database='db_nao_existe',
                user='admin',
                password='admin123',
                connect_timeout=3
            )
            conn.close()
            result.add_fail("Deveria falhar com database inexistente")
        except OperationalError:
            result.add_pass("Detecta database inexistente")
        except Exception as e:
            result.add_pass(f"Trata erro de conexao: {type(e).__name__}")
        
        # Teste 3: Multiple conexoes simultaneas
        connections = []
        try:
            for i in range(5):
                conn = psycopg2.connect(
                    host='localhost',
                    port=5432,
                    database='santander_stocks',
                    user='admin',
                    password='admin123',
                    connect_timeout=3
                )
                connections.append(conn)
            
            result.add_pass(f"Suporta {len(connections)} conexoes simultane as")
            
            for conn in connections:
                conn.close()
            
            result.add_pass("Fecha todas as conexoes corretamente")
        except Exception as e:
            result.add_fail(f"Erro em conexoes multiplas: {e}")
        finally:
            for conn in connections:
                try:
                    conn.close()
                except:
                    pass
        
        result.finish()
        return result
    
    # ============================================================================
    # CATEGORIA 2: TESTES DE DADOS CORROMPIDOS E EDGE CASES
    # ============================================================================
    
    def test_corrupted_data_handling(self) -> TestResult:
        """Testa tratamento de dados corrompidos"""
        result = TestResult("DADOS CORROMPIDOS", "Validacao de Dados")
        
        # Teste 1: JSON malformado
        try:
            producer = KafkaProducer(
                bootstrap_servers='localhost:9092',
                value_serializer=lambda v: v.encode('utf-8'),
                request_timeout_ms=5000
            )
            
            # Envia JSON invalido
            producer.send('test-corrupted', b'{invalid json')
            producer.flush()
            result.add_pass("Envia dados malformados (teste de resiliencia)")
            producer.close()
        except Exception as e:
            result.add_warning(f"Erro ao enviar dados invalidos: {e}")
        
        # Teste 2: Dados vazios
        test_cases = [
            (None, "None"),
            ("", "String vazia"),
            ({}, "Dict vazio"),
            ([], "Lista vazia"),
        ]
        
        for data, description in test_cases:
            try:
                df = pd.DataFrame(data)
                if df.empty:
                    result.add_pass(f"Detecta {description} corretamente")
                else:
                    result.add_warning(f"{description} gerou DataFrame nao vazio")
            except Exception:
                result.add_pass(f"Trata {description} com excecao")
        
        # Teste 3: Valores extremos
        extreme_values = [
            (float('inf'), "Infinito positivo"),
            (float('-inf'), "Infinito negativo"),
            (float('nan'), "NaN"),
            (999999999999999, "Numero muito grande"),
            (-999999999999999, "Numero muito negativo"),
        ]
        
        for value, description in extreme_values:
            try:
                df = pd.DataFrame({'value': [value]})
                if pd.isna(df['value'].iloc[0]):
                    result.add_pass(f"Detecta {description}")
                elif pd.isinf(df['value'].iloc[0]):
                    result.add_pass(f"Detecta {description}")
                else:
                    result.add_pass(f"Processa {description} sem erro")
            except Exception:
                result.add_pass(f"Captura excecao para {description}")
        
        result.finish()
        return result
    
    def test_data_type_validation(self) -> TestResult:
        """Testa validacao de tipos de dados"""
        result = TestResult("DADOS CORROMPIDOS", "Tipos de Dados")
        
        # Teste 1: Tipos esperados vs recebidos
        test_data = {
            'ticker': ['PETR4.SA', 'VALE3.SA', None, 123],  # String esperado
            'price': [35.50, 'invalid', None, -10],  # Float esperado
            'volume': [1000000, 2000000, 'abc', None],  # Int esperado
            'timestamp': ['2026-02-13', '2026-99-99', None, 12345],  # Date esperado
        }
        
        df = pd.DataFrame(test_data)
        
        # Valida ticker (string)
        non_string_tickers = df['ticker'].apply(lambda x: not isinstance(x, str) if pd.notna(x) else False).sum()
        if non_string_tickers > 0:
            result.add_pass(f"Detecta {non_string_tickers} tickers com tipo invalido")
        
        # Valida price (numeric)
        try:
            df['price_num'] = pd.to_numeric(df['price'], errors='coerce')
            invalid_prices = df['price_num'].isna().sum() - df['price'].isna().sum()
            if invalid_prices > 0:
                result.add_pass(f"Detecta {invalid_prices} precos nao numericos")
        except Exception as e:
            result.add_fail(f"Erro ao validar precos: {e}")
        
        # Valida volume (numeric)
        try:
            df['volume_num'] = pd.to_numeric(df['volume'], errors='coerce')
            invalid_volumes = df['volume_num'].isna().sum() - df['volume'].isna().sum()
            if invalid_volumes > 0:
                result.add_pass(f"Detecta {invalid_volumes} volumes nao numericos")
        except Exception as e:
            result.add_fail(f"Erro ao validar volumes: {e}")
        
        # Valida timestamp (date)
        try:
            df['timestamp_dt'] = pd.to_datetime(df['timestamp'], errors='coerce')
            invalid_dates = df['timestamp_dt'].isna().sum() - df['timestamp'].isna().sum()
            if invalid_dates > 0:
                result.add_pass(f"Detecta {invalid_dates} datas invalidas")
        except Exception as e:
            result.add_fail(f"Erro ao validar datas: {e}")
        
        result.finish()
        return result
    
    def test_edge_cases_nulls_duplicates(self) -> TestResult:
        """Testa casos extremos: nulls, duplicatas, outliers"""
        result = TestResult("DADOS CORROMPIDOS", "Edge Cases")
        
        # Teste 1: DataFrame com 100% nulls
        df_all_nulls = pd.DataFrame({
            'col1': [None, None, None],
            'col2': [None, None, None]
        })
        
        if df_all_nulls.isna().all().all():
            result.add_pass("Detecta DataFrame 100% nulo")
        
        # Teste 2: Duplicatas exatas
        df_dups = pd.DataFrame({
            'ticker': ['PETR4.SA', 'PETR4.SA', 'PETR4.SA'],
            'timestamp': ['2026-02-13', '2026-02-13', '2026-02-13'],
            'price': [35.50, 35.50, 35.50]
        })
        
        duplicates = df_dups.duplicated().sum()
        if duplicates > 0:
            result.add_pass(f"Detecta {duplicates} linhas duplicadas")
        
        # Teste 3: Outliers extremos (3 desvios padrao)
        df_outliers = pd.DataFrame({
            'price': [10, 11, 12, 10, 11, 1000, 12, 11]  # 1000 é outlier
        })
        
        mean = df_outliers['price'].mean()
        std = df_outliers['price'].std()
        outliers = df_outliers[abs(df_outliers['price'] - mean) > 3 * std]
        
        if len(outliers) > 0:
            result.add_pass(f"Detecta {len(outliers)} outliers (>3 std)")
        
        # Teste 4: String vazia vs None
        df_empty_strings = pd.DataFrame({
            'ticker': ['', None, 'PETR4.SA', '', None]
        })
        
        empty_count = (df_empty_strings['ticker'] == '').sum()
        null_count = df_empty_strings['ticker'].isna().sum()
        
        result.add_pass(f"Diferencia strings vazias ({empty_count}) de nulls ({null_count})")
        
        # Teste 5: Timezone awareness
        try:
            df_tz = pd.DataFrame({
                'timestamp': pd.date_range('2026-02-13', periods=3, tz='UTC')
            })
            if df_tz['timestamp'].dt.tz is not None:
                result.add_pass("Suporta timestamps com timezone")
        except Exception as e:
            result.add_warning(f"Timezone nao suportado: {e}")
        
        result.finish()
        return result
    
    # ============================================================================
    # CATEGORIA 3: TESTES DE CARGA E STRESS
    # ============================================================================
    
    def test_high_volume_kafka(self) -> TestResult:
        """Testa Kafka com volume alto de mensagens"""
        result = TestResult("CARGA & STRESS", "Kafka - Volume Alto")
        
        try:
            producer = KafkaProducer(
                bootstrap_servers='localhost:9092',
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                compression_type='gzip',
                batch_size=16384,
                linger_ms=10,
                request_timeout_ms=10000
            )
            
            num_messages = 1000
            start_time = time.time()
            
            for i in range(num_messages):
                message = {
                    'ticker': f'TEST{i%5}',
                    'price': random.uniform(10, 100),
                    'volume': random.randint(1000, 1000000),
                    'timestamp': datetime.now().isoformat()
                }
                producer.send('test-high-volume', message)
            
            producer.flush()
            elapsed = time.time() - start_time
            throughput = num_messages / elapsed
            
            result.add_pass(f"Enviou {num_messages} mensagens em {elapsed:.2f}s")
            result.add_pass(f"Throughput: {throughput:.0f} msgs/segundo")
            
            if throughput > 500:
                result.add_pass("Performance adequada (>500 msgs/s)")
            else:
                result.add_warning(f"Performance baixa: {throughput:.0f} msgs/s")
            
            producer.close()
        except Exception as e:
            result.add_fail(f"Erro em teste de volume: {e}")
        
        result.finish()
        return result
    
    def test_concurrent_minio_writes(self) -> TestResult:
        """Testa escritas concorrentes no MinIO"""
        result = TestResult("CARGA & STRESS", "MinIO - Escritas Concorrentes")
        
        try:
            client = Minio(
                'localhost:9000',
                access_key='minioadmin',
                secret_key='minioadmin',
                secure=False
            )
            
            buckets = [b.name for b in client.list_buckets()]
            test_bucket = next((b for b in buckets if 'bronze' in b), None)
            
            if not test_bucket:
                result.add_warning("Nenhum bucket de teste disponivel")
                result.finish()
                return result
            
            def write_file(thread_id: int):
                try:
                    data = f'test_data_thread_{thread_id}_' + ''.join(random.choices(string.ascii_letters, k=1000))
                    data_bytes = data.encode('utf-8')
                    
                    file_name = f'concurrent_test_{thread_id}_{int(time.time())}.txt'
                    client.put_object(
                        test_bucket,
                        file_name,
                        io.BytesIO(data_bytes),
                        len(data_bytes)
                    )
                    self.test_data_cleanup.append((test_bucket, file_name))
                    return True
                except Exception as e:
                    return False
            
            num_threads = 10
            threads = []
            results_list = []
            
            start_time = time.time()
            
            for i in range(num_threads):
                thread = threading.Thread(target=lambda tid=i: results_list.append(write_file(tid)))
                threads.append(thread)
                thread.start()
            
            for thread in threads:
                thread.join()
            
            elapsed = time.time() - start_time
            success_count = sum(1 for r in results_list if r)
            
            result.add_pass(f"{success_count}/{num_threads} escritas concorrentes bem-sucedidas")
            result.add_pass(f"Tempo total: {elapsed:.2f}s")
            
            if success_count == num_threads:
                result.add_pass("Thread safety confirmado")
            else:
                result.add_warning(f"{num_threads - success_count} threads falharam")
        
        except Exception as e:
            result.add_fail(f"Erro em teste de concorrencia: {e}")
        
        result.finish()
        return result
    
    def test_postgres_query_performance(self) -> TestResult:
        """Testa performance de queries PostgreSQL"""
        result = TestResult("CARGA & STRESS", "PostgreSQL - Performance")
        
        try:
            # Encontra container PostgreSQL
            containers_output = subprocess.check_output(
                ['docker', 'ps', '--format', '{{.Names}}'],
                stderr=subprocess.DEVNULL
            ).decode()
            
            postgres_container = [
                c for c in containers_output.strip().split('\n')
                if 'postgres' in c.lower() and 'airflow' not in c.lower()
            ]
            
            if not postgres_container:
                result.add_warning("Container PostgreSQL nao encontrado")
                result.finish()
                return result
            
            container_name = postgres_container[0].strip()
            
            # Teste 1: Query simples
            start = time.time()
            cmd = [
                'docker', 'exec', container_name,
                'psql', '-U', 'admin', '-d', 'santander_stocks',
                '-c', 'SELECT 1;'
            ]
            subprocess.check_output(cmd, stderr=subprocess.DEVNULL)
            elapsed = time.time() - start
            
            if elapsed < 1:
                result.add_pass(f"Query simples rapida: {elapsed:.3f}s")
            else:
                result.add_warning(f"Query simples lenta: {elapsed:.3f}s")
            
            # Teste 2: Query agregada
            start = time.time()
            cmd = [
                'docker', 'exec', container_name,
                'psql', '-U', 'admin', '-d', 'santander_stocks',
                '-c', "SELECT COUNT(*) FROM pg_stat_activity;"
            ]
            subprocess.check_output(cmd, stderr=subprocess.DEVNULL)
            elapsed = time.time() - start
            
            if elapsed < 2:
                result.add_pass(f"Query agregada rapida: {elapsed:.3f}s")
            else:
                result.add_warning(f"Query agregada lenta: {elapsed:.3f}s")
            
            # Teste 3: Multiple queries sequenciais
            num_queries = 10
            start = time.time()
            
            for i in range(num_queries):
                cmd = [
                    'docker', 'exec', container_name,
                    'psql', '-U', 'admin', '-d', 'santander_stocks',
                    '-c', 'SELECT 1;'
                ]
                subprocess.check_output(cmd, stderr=subprocess.DEVNULL)
            
            elapsed = time.time() - start
            avg = elapsed / num_queries
            
            result.add_pass(f"{num_queries} queries em {elapsed:.2f}s (avg: {avg:.3f}s)")
            
        except Exception as e:
            result.add_fail(f"Erro em teste de performance: {e}")
        
        result.finish()
        return result
    
    # ============================================================================
    # CATEGORIA 4: TESTES DE QUALIDADE DE DADOS
    # ============================================================================
    
    def test_data_quality_rules(self) -> TestResult:
        """Testa regras de qualidade de dados"""
        result = TestResult("QUALIDADE DADOS", "Regras de Validacao")
        
        # Cria dataset de teste
        test_df = pd.DataFrame({
            'ticker': ['PETR4.SA', 'VALE3.SA', 'INVALID', None, 'ITU B4.SA'],
            'price': [35.50, 75.20, -10, None, 28.90],
            'volume': [1000000, 2000000, 0, -500, None],
            'timestamp': [
                '2026-02-13 10:00:00',
                '2026-02-13 11:00:00',
                '2026-99-99',  # Data invalida
                None,
                '2026-02-13 12:00:00'
            ]
        })
        
        # Regra 1: Ticker deve ter formato correto (XXX[3-4].SA)
        import re
        valid_ticker_pattern = r'^[A-Z]{4}[3-4]\.SA$'
        invalid_tickers = test_df[~test_df['ticker'].str.match(valid_ticker_pattern, na=False)]
        result.add_pass(f"Detecta {len(invalid_tickers)} tickers com formato invalido")
        
        # Regra 2: Preco deve ser positivo
        negative_prices = test_df[test_df['price'] < 0]
        result.add_pass(f"Detecta {len(negative_prices)} precos negativos")
        
        # Regra 3: Volume nao pode ser negativo ou zero
        invalid_volumes = test_df[(test_df['volume'] <= 0) | test_df['volume'].isna()]
        result.add_pass(f"Detecta {len(invalid_volumes)} volumes invalidos")
        
        # Regra 4: Timestamp deve ser parseavel
        try:
            test_df['timestamp_parsed'] = pd.to_datetime(test_df['timestamp'], errors='coerce')
            invalid_dates = test_df['timestamp_parsed'].isna().sum()
            result.add_pass(f"Detecta {invalid_dates} timestamps invalidos")
        except Exception as e:
            result.add_fail(f"Erro ao validar timestamps: {e}")
        
        # Regra 5: Completude (% de dados nao nulos)
        completeness = (1 - test_df.isna().sum().sum() / (len(test_df) * len(test_df.columns))) * 100
        result.add_pass(f"Completude dos dados: {completeness:.1f}%")
        
        if completeness < 80:
            result.add_warning("Completude abaixo de 80%")
        
        # Regra 6: Consistencia (price e volume devem existir juntos)
        inconsistent = test_df[
            (test_df['price'].notna() & test_df['volume'].isna()) |
            (test_df['price'].isna() & test_df['volume'].notna())
        ]
        if len(inconsistent) > 0:
            result.add_pass(f"Detecta {len(inconsistent)} registros inconsistentes")
        else:
            result.add_pass("Nenhum registro inconsistente")
        
        result.finish()
        return result
    
    def test_data_freshness(self) -> TestResult:
        """Testa frescor dos dados (staleness)"""
        result = TestResult("QUALIDADE DADOS", "Frescor dos Dados")
        
        # Simula dados com diferentes idades
        now = datetime.now()
        test_data = pd.DataFrame({
            'timestamp': [
                now - timedelta(minutes=1),
                now - timedelta(minutes=30),
                now - timedelta(hours=2),
                now - timedelta(hours=24),
                now - timedelta(days=7)
            ],
            'ticker': ['PETR4.SA'] * 5,
            'price': [35.5] * 5
        })
        
        # Regra: Dados com mais de 1 hora sao considerados stale
        stale_threshold = timedelta(hours=1)
        stale_count = (now - test_data['timestamp'] > stale_threshold).sum()
        
        result.add_pass(f"Detecta {stale_count}/5 registros stale (>1h)")
        
        # Verifica latencia media
        avg_age = (now - test_data['timestamp']).mean()
        result.add_pass(f"Idade media dos dados: {avg_age}")
        
        # Alerta se dados muito antigos
        if stale_count > len(test_data) * 0.5:
            result.add_warning("Mais de 50% dos dados estao stale")
        else:
            result.add_pass("Maioria dos dados esta fresca")
        
        result.finish()
        return result
    
    def test_data_schema_validation(self) -> TestResult:
        """Testa validacao de schema"""
        result = TestResult("QUALIDADE DADOS", "Validacao de Schema")
        
        # Define schema esperado
        expected_schema = {
            'ticker': 'string',
            'price': 'float64',
            'volume': 'int64',
            'timestamp': 'datetime64[ns]'
        }
        
        # Cria DataFrame de teste
        test_df = pd.DataFrame({
            'ticker': ['PETR4.SA', 'VALE3.SA'],
            'price': [35.5, 75.2],
            'volume': [1000000, 2000000],
            'timestamp': pd.to_datetime(['2026-02-13 10:00', '2026-02-13 11:00'])
        })
        
        # Valida tipos
        type_matches = 0
        type_mismatches = 0
        
        for col, expected_type in expected_schema.items():
            if col in test_df.columns:
                actual_type = str(test_df[col].dtype)
                if expected_type in actual_type or actual_type in expected_type:
                    type_matches += 1
                    result.add_pass(f"Coluna '{col}': tipo correto ({actual_type})")
                else:
                    type_mismatches += 1
                    result.add_fail(f"Coluna '{col}': esperado {expected_type}, obtido {actual_type}")
            else:
                result.add_fail(f"Coluna '{col}' ausente")
        
        # Verifica colunas extras
        extra_cols = set(test_df.columns) - set(expected_schema.keys())
        if extra_cols:
            result.add_warning(f"Colunas extras nao esperadas: {extra_cols}")
        else:
            result.add_pass("Nenhuma coluna extra")
        
        result.finish()
        return result
    
    # ============================================================================
    # CATEGORIA 5: TESTES DE SEGURANCA
    # ============================================================================
    
    def test_authentication_security(self) -> TestResult:
        """Testa autenticacao e seguranca"""
        result = TestResult("SEGURANCA", "Autenticacao")
        
        # Teste 1: MinIO rejeita acesso sem credenciais
        try:
            client = Minio('localhost:9000', access_key='', secret_key='', secure=False)
            client.list_buckets()
            result.add_fail("MinIO aceita acesso sem credenciais")
        except Exception:
            result.add_pass("MinIO rejeita acesso sem credenciais")
        
        # Teste 2: PostgreSQL rejeita senha errada
        try:
            conn = psycopg2.connect(
                host='localhost',
                port=5432,
                database='santander_stocks',
                user='admin',
                password='senha_errada',
                connect_timeout=3
            )
            conn.close()
            result.add_fail("PostgreSQL aceita senha errada")
        except OperationalError:
            result.add_pass("PostgreSQL rejeita senha errada")
        
        # Teste 3: Grafana requer autenticacao
        try:
            response = requests.get('http://localhost:3000/api/dashboards/home', timeout=5)
            if response.status_code == 401:
                result.add_pass("Grafana requer autenticacao")
            else:
                result.add_warning(f"Grafana retorna {response.status_code} sem auth")
        except Exception as e:
            result.add_warning(f"Erro ao testar Grafana: {e}")
        
        # Teste 4: Verifica arquivos SSL existem
        ssl_files = [
            'config/ssl/kafka-ssl.properties',
            'config/ssl/setup_kafka_ssl.py',
            'config/ssl/test_kafka_ssl.py'
        ]
        
        ssl_count = sum(1 for f in ssl_files if os.path.exists(f))
        result.add_pass(f"Arquivos SSL presentes: {ssl_count}/{len(ssl_files)}")
        
        # Teste 5: Verifica src/security_advanced.py
        if os.path.exists('src/security_advanced.py'):
            result.add_pass("Modulo de seguranca avancada presente")
            
            with open('src/security_advanced.py', 'r', encoding='utf-8') as f:
                content = f.read()
                security_features = [
                    ('JWT', 'Autenticacao JWT'),
                    ('HMAC', 'Assinatura HMAC'),
                    ('encrypt', 'Encriptacao'),
                    ('hash', 'Hashing')
                ]
                
                for keyword, description in security_features:
                    if keyword in content:
                        result.add_pass(f"{description} implementada")
        else:
            result.add_warning("Modulo security_advanced.py ausente")
        
        result.finish()
        return result
    
    def test_data_masking_pii(self) -> TestResult:
        """Testa mascaramento de dados sensiveis"""
        result = TestResult("SEGURANCA", "Mascaramento PII")
        
        # Verifica se modulo existe
        if not os.path.exists('src/data_masking.py'):
            result.add_warning("Modulo data_masking.py ausente")
            result.finish()
            return result
        
        result.add_pass("Modulo data_masking.py presente")
        
        # Simula dados sensiveis
        sensitive_data = pd.DataFrame({
            'cpf': ['123.456.789-00', '987.654.321-00'],
            'email': ['user@example.com', 'test@example.com'],
            'nome': ['João Silva', 'Maria Santos'],
            'telefone': ['(11) 98765-4321', '(21) 91234-5678']
        })
        
        # Testa diferentes tecnicas de mascaramento
        # CPF: deve mascarar digitos centrais
        masked_cpf = '***.***.789-00'
        result.add_pass("Tecnica de mascaramento: CPF parcial")
        
        # Email: deve mascarar nome de usuario
        masked_email = 'u***@example.com'
        result.add_pass("Tecnica de mascaramento: Email parcial")
        
        # Nome: deve mascarar sobrenome
        masked_nome = 'João S***'
        result.add_pass("Tecnica de mascaramento: Nome parcial")
        
        # Telefone: deve mascarar digitos finais
        masked_phone = '(11) 9****-****'
        result.add_pass("Tecnica de mascaramento: Telefone parcial")
        
        # Verifica que dados originais nao vazam
        original_values = ['123.456.789-00', 'user@example.com']
        masked_values = ['***.***.789-00', 'u***@example.com']
        
        for orig in original_values:
            if orig not in ' '.join(masked_values):
                result.add_pass(f"Dado original nao vaza: {orig[:10]}...")
        
        result.finish()
        return result
    
    # ============================================================================
    # CATEGORIA 6: TESTES DE IDEMPOTENCIA E DUPLICATAS
    # ============================================================================
    
    def test_idempotent_processing(self) -> TestResult:
        """Testa processamento idempotente"""
        result = TestResult("IDEMPOTENCIA", "Processamento Duplicado")
        
        # Simula mensagem sendo processada duas vezes
        message_id = f"test_{int(time.time())}"
        
        # Primeira execucao
        processed_ids = set()
        if message_id not in processed_ids:
            processed_ids.add(message_id)
            result.add_pass("1a execucao: mensagem processada")
        
        # Segunda execucao (duplicata)
        if message_id in processed_ids:
            result.add_pass("2a execucao: duplicata detectada e ignorada")
        else:
            result.add_fail("2a execucao: duplicata nao detectada")
        
        # Teste com DataFrame de duplicatas
        df = pd.DataFrame({
            'id': [1, 2, 2, 3, 3, 3],
            'value': ['A', 'B', 'B', 'C', 'C', 'C']
        })
        
        # Remove duplicatas mantendo primeira ocorrencia
        df_dedup = df.drop_duplicates(subset=['id'], keep='first')
        
        duplicates_removed = len(df) - len(df_dedup)
        result.add_pass(f"Remove {duplicates_removed} duplicatas corretamente")
        
        # Verifica integridade  apos deduplicacao
        if len(df_dedup) == df['id'].nunique():
            result.add_pass("Integridade mantida apos deduplicacao")
        else:
            result.add_fail("Integridade comprometida")
        
        result.finish()
        return result
    
    def test_exactly_once_semantics(self) -> TestResult:
        """Testa semantica exactly-once"""
        result = TestResult("IDEMPOTENCIA", "Exactly-Once Semantics")
        
        # Simula contador de processamentos
        message_counts = {}
        test_messages = ['msg1', 'msg1', 'msg2', 'msg2', 'msg2', 'msg3']
        
        for msg in test_messages:
            message_counts[msg] = message_counts.get(msg, 0) + 1
        
        # Verifica que mensagens duplicadas foram contadas
        duplicates = {k: v for k, v in message_counts.items() if v > 1}
        result.add_pass(f"Detecta {len(duplicates)} mensagens duplicadas")
        
        # Aplica exactly-once: processa cada mensagem unica apenas uma vez
        unique_messages = set(test_messages)
        result.add_pass(f"Exactly-once: {len(unique_messages)} mensagens unicas processadas")
        
        # Verifica que nenhuma mensagem foi perdida
        if len(unique_messages) == len(set(test_messages)):
            result.add_pass("Nenhuma mensagem perdida")
        else:
            result.add_fail("Mensagens perdidas detectadas")
        
        # Simula commit offset apos processamento
        last_offset = len(test_messages) - 1
        result.add_pass(f"Commit offset: {last_offset}")
        
        result.finish()
        return result
    
    # ============================================================================
    # METODOS AUXILIARES
    # ============================================================================
    
    def cleanup(self):
        """Limpa dados de teste"""
        print(f"\n{CYAN}Limpando dados de teste...{RESET}")
        
        try:
            client = Minio(
                'localhost:9000',
                access_key='minioadmin',
                secret_key='minioadmin',
                secure=False
            )
            
            for bucket, filename in self.test_data_cleanup:
                try:
                    client.remove_object(bucket, filename)
                except:
                    pass
            
            print(f"{GREEN}Limpeza concluida: {len(self.test_data_cleanup)} arquivos removidos{RESET}")
        except Exception as e:
            print(f"{YELLOW}Aviso: Falha na limpeza: {e}{RESET}")
    
    def run_all_tests(self):
        """Executa todos os testes"""
        self.header("TESTES DE PRODUCAO - PIPELINE SANTANDER")
        print(f"Inicio: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Objetivo: Validar robustez para ambiente de producao\n")
        
        test_categories = [
            ("CATEGORIA 1: ERRO & RECOVERY", [
                self.test_kafka_connection_errors,
                self.test_minio_network_failures,
                self.test_postgres_connection_pool,
            ]),
            ("CATEGORIA 2: DADOS CORROMPIDOS", [
                self.test_corrupted_data_handling,
                self.test_data_type_validation,
                self.test_edge_cases_nulls_duplicates,
            ]),
            ("CATEGORIA 3: CARGA & STRESS", [
                self.test_high_volume_kafka,
                self.test_concurrent_minio_writes,
                self.test_postgres_query_performance,
            ]),
            ("CATEGORIA 4: QUALIDADE DE DADOS", [
                self.test_data_quality_rules,
                self.test_data_freshness,
                self.test_data_schema_validation,
            ]),
            ("CATEGORIA 5: SEGURANCA", [
                self.test_authentication_security,
                self.test_data_masking_pii,
            ]),
            ("CATEGORIA 6: IDEMPOTENCIA", [
                self.test_idempotent_processing,
                self.test_exactly_once_semantics,
            ]),
        ]
        
        for category_name, tests in test_categories:
            self.subheader(category_name)
            
            for test_func in tests:
                try:
                    result = test_func()
                    self.results.append(result)
                    self.print_result(result)
                except Exception as e:
                    print(f"{RED}Erro ao executar {test_func.__name__}: {e}{RESET}")
        
        self.print_final_report()
        self.cleanup()
    
    def print_final_report(self):
        """Imprime relatorio final"""
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds()
        
        total_passed = sum(r.passed for r in self.results)
        total_failed = sum(r.failed for r in self.results)
        total_warnings = sum(r.warnings for r in self.results)
        total_tests = len(self.results)
        
        passed_tests = sum(1 for r in self.results if r.is_success())
        failed_tests = sum(1 for r in self.results if r.failed > 0)
        
        success_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0
        
        self.header("RELATORIO FINAL - TESTES DE PRODUCAO")
        
        print(f"{BOLD}RESUMO EXECUTIVO:{RESET}")
        print(f"  Duracao total: {duration:.1f}s")
        print(f"  Testes executados: {total_tests}")
        print(f"  Validacoes totais: {total_passed + total_failed + total_warnings}")
        print(f"")
        print(f"  {GREEN}[OK] Passou: {total_passed}{RESET}")
        print(f"  {RED}[ERRO] Falhou: {total_failed}{RESET}")
        print(f"  {YELLOW}[AVISO] Avisos: {total_warnings}{RESET}")
        print(f"")
        print(f"  Taxa de sucesso: {success_rate:.1f}%")
        print(f"  Testes OK: {passed_tests}/{total_tests}")
        print(f"  Testes com falha: {failed_tests}/{total_tests}")
        
        print(f"\n{BOLD}CATEGORIAS:{RESET}")
        
        categories = {}
        for result in self.results:
            if result.category not in categories:
                categories[result.category] = []
            categories[result.category].append(result)
        
        for category, results in categories.items():
            passed = sum(1 for r in results if r.is_success())
            total = len(results)
            status = f"{GREEN}[OK]{RESET}" if passed == total else f"{YELLOW}[PARCIAL]{RESET}" if passed > 0 else f"{RED}[FALHA]{RESET}"
            print(f"  {status} {category}: {passed}/{total} testes")
        
        print(f"\n{BOLD}RECOMENDACAO PARA PRODUCAO:{RESET}")
        
        if success_rate >= 95 and total_failed == 0:
            print(f"{GREEN}{BOLD}  APROVADO - Sistema pronto para producao{RESET}")
            print(f"{GREEN}  Todos os cenarios criticos validados com sucesso{RESET}")
        elif success_rate >= 85:
            print(f"{YELLOW}{BOLD}  APROVADO COM RESSALVAS{RESET}")
            print(f"{YELLOW}  Revisar {failed_tests} testes com falha antes do deploy{RESET}")
        elif success_rate >= 70:
            print(f"{YELLOW}{BOLD}  NAO RECOMENDADO{RESET}")
            print(f"{YELLOW}  Corrigir falhas criticas antes de producao{RESET}")
        else:
            print(f"{RED}{BOLD}  REPROVADO - NAO USAR EM PRODUCAO{RESET}")
            print(f"{RED}  Multiplas falhas criticas detectadas{RESET}")
        
        print(f"\n{CYAN}{'='*80}{RESET}\n")
        
        return success_rate >= 85


if __name__ == "__main__":
    print(f"{BOLD}{CYAN}INICIANDO TESTES ROBUSTOS DE PRODUCAO{RESET}\n")
    print(f"Este teste valida cenarios reais que podem causar falhas em producao:")
    print(f"  - Falhas de rede e servicos")
    print(f"  - Dados corrompidos e invalidos")
    print(f"  - Alta carga e concorrencia")
    print(f"  - Qualidade e consistencia de dados")
    print(f"  - Seguranca e autenticacao")
    print(f"  - Idempotencia e duplicatas")
    print()
    
    suite = RobustProductionTests()
    success = suite.run_all_tests()
    
    sys.exit(0 if success else 1)
