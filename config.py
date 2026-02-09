"""
Configuração centralizada do pipeline de dados
"""

# Caminhos
BRONZE_PATH = "/Volumes/case_santander/dados/bronze"
SILVER_PATH = "/Volumes/case_santander/dados/silver"
GOLD_PATH = "/Volumes/case_santander/dados/gold"

# Configurações de timeout
API_TIMEOUT = 30
REQUEST_RETRIES = 3
RETRY_WAIT_TIME = 2

# Tickers da B3
TICKERS_B3 = [
    "PETR4.SA",  # Petrobras
    "VALE3.SA",  # Vale
    "ITUB4.SA",  # Itaú
    "BBDC4.SA",  # Bradesco
    "ABEV3.SA",  # Ambev
    "WEGE3.SA",  # WEG
    "RENT3.SA",  # Localiza
    "BBAS3.SA",  # Banco do Brasil
    "MGLU3.SA",  # Magazine Luiza
    "LREN3.SA"   # Lojas Renner
]

# Séries do Banco Central do Brasil
SERIES_BCB = {
    "selic": 432,          # Taxa Selic (% a.a.)
    "ipca": 433,           # IPCA (índice)
    "dolar_ptax": 1,       # Dólar PTAX
    "cdi": 12,             # CDI (% a.a.)
}

# Período padrão para Yahoo Finance
YAHOO_PERIOD = "1y"
YAHOO_LOOK_BACK_DAYS = 365

# Mapeamento de colunas para padronização Delta Lake
COLUMN_MAPPING = {
    'Date': 'date',
    'Open': 'open',
    'High': 'high',
    'Low': 'low',
    'Close': 'close',
    'Volume': 'volume',
    'Dividends': 'dividends',
    'Stock Splits': 'stock_splits',
    'ticker': 'ticker',
    'extracted_at': 'extracted_at',
    'symbol': 'symbol',
    'shortName': 'short_name',
    'regularMarketPrice': 'regular_market_price',
    'regularMarketChangePercent': 'regular_market_change_percent',
    'serie': 'serie',
    'valor': 'value',
    'data': 'date'
}

# Mapeamento de fontes para nomes de tabelas
SOURCE_TO_TABLE = {
    "Yahoo Finance": "yahoo_stocks",
    "Brapi": "brapi_quotes",
    "BCB": "bcb_series"
}

# Configurações de logging
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
LOG_LEVEL = 'INFO'

# Colunas de data para conversão
DATETIME_COLUMNS = ["date", "extracted_at"]

# Partição padrão
DEFAULT_PARTITION_COL = "extracted_at"
