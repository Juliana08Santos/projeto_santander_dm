"""
[CONFIG] Configurações do Pipeline - Tudo centralizado aqui!

Aqui é onde você ajusta o comportamento do pipeline inteiro sem mexer no código real.
Quer buscar mais ações? Mudar período? É só mudar aqui e pronto!

Por que centralizar?
- Fácil de manter: não precisa caçar configuração em 10 arquivos diferentes
- Troca rápida: muda de local pra nuvem em segundos  
- Seguro: evita valores "mágicos" espalhados no código
"""

# ==================== ONDE SALVAR OS DADOS ====================
# Cada camada (Bronze/Silver/Gold) tem sua pasta
BRONZE_PATH = "/Volumes/case_santander/dados/bronze"  # Dados crus, do jeito que vieram
SILVER_PATH = "/Volumes/case_santander/dados/silver"  # Dados limpos e prontos
GOLD_PATH = "/Volumes/case_santander/dados/gold"      # Métricas e agregações finais

# ==================== CONFIGURAÇÕES DE API ====================
# Quanto tempo esperar antes de desistir (em segundos)
API_TIMEOUT = 30  # 30 segundos é suficiente

# Se der erro, tenta de novo quantas vezes?
REQUEST_RETRIES = 3  # Tenta 3 vezes antes de desistir

# Quanto esperar entre tentativas (pra não spammar a API)
RETRY_WAIT_TIME = 2  # 2 segundos entre cada tentativa

# ==================== AÇÕES DA BOLSA (B3) ====================
# As 10 ações mais negociadas - quer adicionar mais? Só colocar na lista!
TICKERS_B3 = [
    "PETR4.SA",  # Petrobras - Petróleo e gás
    "VALE3.SA",  # Vale - Mineração (ferro)
    "ITUB4.SA",  # Itaú Unibanco - Banco líder
    "BBDC4.SA",  # Bradesco - Segundo maior banco
    "ABEV3.SA",  # Ambev - Cerveja (Brahma, Skol...)
    "WEGE3.SA",  # WEG - Motores elétricos
    "RENT3.SA",  # Localiza - Aluguel de carros
    "BBAS3.SA",  # Banco do Brasil - Banco público
    "MGLU3.SA",  # Magazine Luiza - Varejo online
    "LREN3.SA"   # Lojas Renner - Moda e vestuário
]

# ==================== BANCO DE DADOS (PostgreSQL + TimescaleDB) ====================
# Configurações de conexão com segurança (usa variáveis de ambiente)
import os

POSTGRES_CONFIG = {
    'host': os.getenv('POSTGRES_HOST', 'localhost'),
    'port': int(os.getenv('POSTGRES_PORT', 5432)),
    'database': os.getenv('POSTGRES_DB', 'santander_stocks'),
    'user': os.getenv('POSTGRES_USER', 'admin'),
    'password': os.getenv('POSTGRES_PASSWORD', 'admin123')  # Senha padrão (mude em produção)
}

# ==================== KAFKA ====================
# Configurações de streaming (segurança com env vars)
KAFKA_CONFIG = {
    'bootstrap_servers': os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092'),
    'topic': os.getenv('KAFKA_TOPIC', 'stock-prices'),
    'consumer_group': os.getenv('KAFKA_CONSUMER_GROUP', 'santander-consumer-group')
}

# ==================== MINIO (S3-Compatible Storage) ====================
# Armazenamento cloud local (segurança com env vars)
MINIO_CONFIG = {
    'endpoint': os.getenv('MINIO_ENDPOINT', 'localhost:9000'),
    'access_key': os.getenv('MINIO_ACCESS_KEY', 'minioadmin'),
    'secret_key': os.getenv('MINIO_SECRET_KEY', 'minioadmin'),
    'bucket': os.getenv('MINIO_BUCKET', 'cloud'),
    'secure': os.getenv('MINIO_SECURE', 'False').lower() == 'true'
}

# ==================== INDICADORES ECONÔMICOS (BANCO CENTRAL) ====================
# Séries que vamos buscar do BCB - cada número é o código deles
SERIES_BCB = {
    "selic": 432,          # Taxa Selic - juros básicos do Brasil (% ao ano)
    "ipca": 433,           # IPCA - inflação oficial (índice)
    "dolar_ptax": 1,       # Dólar PTAX - quanto vale US$ 1,00
    "cdi": 12,             # CDI - taxa interbancária (% ao ano)
}

# ==================== PERÍODO DE BUSCA (YAHOO FINANCE) ====================
# Quanto tempo de histórico buscar?
YAHOO_PERIOD = "1y"         # "1y" = 1 ano, você pode mudar pra "6mo", "2y", etc
YAHOO_LOOK_BACK_DAYS = 365  # Alternativa em dias: 365 dias = 1 ano

# ==================== PADRONIZAÇÃO DE NOMES ====================
# Traduz os nomes das colunas pra um padrão único (tudo minúsculo, sem espaços)
# Por que? APIs diferentes usam nomes diferentes - isso padroniza!
COLUMN_MAPPING = {
    # Yahoo Finance
    'Date': 'date',
    'Open': 'open',
    'High': 'high',
    'Low': 'low',
    'Close': 'close',
    'Volume': 'volume',
    'Dividends': 'dividends',
    'Stock Splits': 'stock_splits',
    
    # Campos gerais
    'ticker': 'ticker',
    'extracted_at': 'extracted_at',
    'symbol': 'symbol',
    'shortName': 'short_name',
    'regularMarketPrice': 'regular_market_price',
    'regularMarketChangePercent': 'regular_market_change_percent',
    
    # Banco Central
    'serie': 'serie',
    'valor': 'value',
    'data': 'date'
}

# ==================== NOMES DAS TABELAS ====================
# De onde veio cada dado? Isso organiza as tabelas por fonte
SOURCE_TO_TABLE = {
    "Yahoo Finance": "yahoo_stocks",  # Preços de ações
    "Brapi": "brapi_quotes",          # API brasileira de cotações (backup)
    "BCB": "bcb_series"               # Indicadores econômicos
}

# ==================== CONFIGURAÇÕES DE LOG ====================
# Como os logs vão aparecer no terminal/arquivo
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
# Tradução: [Data/Hora] - [Quem logou] - [Tipo: INFO/WARNING/ERROR] - [Mensagem]

LOG_LEVEL = 'INFO'  # Mostra INFO, WARNING e ERROR (esconde DEBUG)

# ==================== COLUNAS DE DATA ====================
# Quais colunas são datas? (pra converter automaticamente)
DATETIME_COLUMNS = ["date", "extracted_at"]

# ==================== PARTICIONAMENTO ====================
# Por qual coluna particionar os dados? (melhora performance!)
DEFAULT_PARTITION_COL = "extracted_at"  # Particiona pela data de extração

# Configuracao de ambiente

# Conexao Databricks configurada

# Configuracoes atualizadas

# Particionamento configurado

# Compressao implementada

# Indices configurados

# Multiplas fontes

# Config por ambiente

# Seguranca melhorada

# Feature flags

# Gestao de recursos

# ==================== CLASSES DE CONFIGURAÇÃO ====================
# Classes para acesso orientado a objetos (compatibilidade)

class KafkaConfig:
    """Configuração do Kafka"""
    BOOTSTRAP_SERVERS = KAFKA_CONFIG['bootstrap_servers']
    TOPIC = KAFKA_CONFIG['topic']
    CONSUMER_GROUP = KAFKA_CONFIG['consumer_group']
    AUTO_OFFSET_RESET = os.getenv('KAFKA_AUTO_OFFSET_RESET', 'earliest')
    CONSUMER_TIMEOUT_MS = int(os.getenv('KAFKA_CONSUMER_TIMEOUT_MS', 5000))

class MinIOConfig:
    """Configuração do MinIO"""
    ENDPOINT = MINIO_CONFIG['endpoint']
    ACCESS_KEY = MINIO_CONFIG['access_key']
    SECRET_KEY = MINIO_CONFIG['secret_key']
    BUCKET = MINIO_CONFIG['bucket']
    SECURE = MINIO_CONFIG['secure']
    
    # Buckets específicos por camada
    BUCKET_BRONZE = 'santander-bronze'
    BUCKET_SILVER = 'santander-silver'
    BUCKET_GOLD = 'santander-gold'
    
    @staticmethod
    def get_buckets():
        """Retorna dicionário de buckets necessários (bronze, silver, gold)"""
        return {
            'bronze': MinIOConfig.BUCKET_BRONZE,
            'silver': MinIOConfig.BUCKET_SILVER,
            'gold': MinIOConfig.BUCKET_GOLD
        }

class ObservabilityConfig:
    """Configuração de observabilidade (Prometheus/Grafana)"""
    PROMETHEUS_PORT = int(os.getenv('PROMETHEUS_PORT', 8000))
    GRAFANA_URL = os.getenv('GRAFANA_URL', 'http://localhost:3000')
    ENABLED = os.getenv('ENABLE_METRICS', 'True').lower() == 'true'
    ENABLE_METRICS = ENABLED  # Alias para compatibilidade

class PipelineConfig:
    """Configuração geral do pipeline"""
    BRONZE_PATH = BRONZE_PATH
    SILVER_PATH = SILVER_PATH
    GOLD_PATH = GOLD_PATH
    TICKERS = TICKERS_B3
    BATCH_SIZE = int(os.getenv('BATCH_SIZE', 1000))
    ENABLE_CACHING = os.getenv('ENABLE_CACHING', 'True').lower() == 'true'
    EXECUTION_DATE_FORMAT = "%Y-%m-%d_%H%M%S"  # Formato para nome de arquivos
    PARQUET_COMPRESSION = os.getenv('PARQUET_COMPRESSION', 'snappy')  # Compressão padrão
