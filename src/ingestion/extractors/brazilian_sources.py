"""
Brazilian Data Sources Extractors
==================================

Extractors específicos para fontes de dados brasileiras reais:
- IBGE (Instituto Brasileiro de Geografia e Estatística)
- Bacen (Banco Central do Brasil)
- Alpha Vantage (alternativa ao Yahoo Finance)

Todas as fontes são GRATUITAS e OFICIAIS (sem mocks!).
"""

import pandas as pd
import requests
from typing import Dict, Any, Optional, List
import logging
from datetime import datetime, timedelta
import time

from .base_extractor import BaseExtractor

logger = logging.getLogger(__name__)


class IBGEExtractor(BaseExtractor):
    """
    Extrator de dados do IBGE (Instituto Brasileiro de Geografia e Estatística).
    
    APIs disponíveis (100% GRÁTIS, sem limite):
    - IPCA (Índice de Preços ao Consumidor Amplo)
    - PIB (Produto Interno Bruto)
    - Taxa de Desemprego
    - População
    - E muito mais...
    
    Documentação: https://servicodados.ibge.gov.br/api/docs
    
    Example:
        >>> # IPCA últimos 12 meses
        >>> extractor = IBGEExtractor()
        >>> df = extractor.extract({'indicator': 'ipca', 'periods': -12})
        
        >>> # PIB último ano
        >>> df = extractor.extract({'indicator': 'pib', 'periods': -4})
    """
    
    BASE_URL = "https://servicodados.ibge.gov.br/api/v3/agregados"
    
    def extract(self, source_config: Dict[str, Any] = None) -> pd.DataFrame:
        """
        Extrai dados do IBGE baseado no indicador especificado.
        
        Args:
            source_config: {'indicator': 'ipca'|'pib', 'periods': int}
            
        Returns:
            DataFrame com dados extraídos
        """
        source_config = source_config or {}
        indicator = source_config.get('indicator', 'ipca')
        periods = source_config.get('periods', -12)
        
        if indicator == 'ipca':
            return self.extract_ipca(periods)
        elif indicator == 'pib':
            return self.extract_pib(periods)
        else:
            raise ValueError(f"Indicador '{indicator}' não suportado. Use 'ipca' ou 'pib'.")
    
    def extract_ipca(self, periods: int = -12) -> pd.DataFrame:
        """
        Extrai dados do IPCA (inflação).
        
        Args:
            periods: Número de períodos (-12 = últimos 12 meses)
            
        Returns:
            DataFrame com colunas: date, ipca_value, ipca_pct_change
        """
        self._start_extraction(f"IBGE IPCA ({periods} periods)")
        
        # API IBGE: Agregado 1737 = IPCA, Variável 63 = Variação mensal
        series_id = "1737"
        variable_id = "63"
        url = f"{self.BASE_URL}/{series_id}/periodos/{periods}/variaveis/{variable_id}"
        
        logger.info(f"Fetching IPCA from IBGE API: {url}")
        
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            # Parse IBGE response
            records = []
            for item in data[0]['resultados'][0]['series'][0]['serie'].items():
                period, value = item
                
                # Parse period (format: YYYYMM)
                year = int(period[:4])
                month = int(period[4:])
                date = datetime(year, month, 1)
                
                records.append({
                    'date': date,
                    'indicator': 'IPCA',
                    'value': float(value) if value != '...' else None,
                    'source': 'IBGE'
                })
            
            df = pd.DataFrame(records)
            df = df.sort_values('date').reset_index(drop=True)
            
            self._end_extraction(df)
            logger.info(f"Successfully extracted {len(df)} IPCA records from IBGE")
            return df
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch IBGE IPCA: {e}")
            raise ConnectionError(f"IBGE API error: {e}")
    
    def extract_pib(self, periods: int = -4) -> pd.DataFrame:
        """
        Extrai dados do PIB (Produto Interno Bruto).
        
        Args:
            periods: Número de períodos trimestrais (-4 = último ano)
            
        Returns:
            DataFrame com colunas: date, indicator, value, source
        """
        self._start_extraction(f"IBGE PIB ({periods} periods)")
        
        # API IBGE: Agregado 1620 = PIB trimestral, Variável 583
        series_id = "1620"
        variable_id = "583"
        url = f"{self.BASE_URL}/{series_id}/periodos/{periods}/variaveis/{variable_id}"
        
        logger.info(f"Fetching PIB from IBGE API: {url}")
        
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            records = []
            for item in data[0]['resultados'][0]['series'][0]['serie'].items():
                period, value = item
                
                # Parse period (format: YYYYQQ, ex: 202301 = 2023 Q1)
                year = int(period[:4])
                quarter = int(period[4:])
                month = quarter * 3  # Q1=3, Q2=6, Q3=9, Q4=12
                date = datetime(year, month, 1)
                
                records.append({
                    'date': date,
                    'indicator': 'PIB',
                    'value': float(value) if value != '...' else None,
                    'source': 'IBGE'
                })
            
            df = pd.DataFrame(records)
            df = df.sort_values('date').reset_index(drop=True)
            
            self._end_extraction(df)
            logger.info(f"Successfully extracted {len(df)} PIB records from IBGE")
            return df
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch IBGE PIB: {e}")
            raise ConnectionError(f"IBGE API error: {e}")


class BacenExtractor(BaseExtractor):
    """
    Extrator de dados do Bacen (Banco Central do Brasil).
    
    APIs disponíveis (100% GRÁTIS):
    - SELIC (taxa de juros)
    - Dólar, Euro (câmbio)
    - IGP-M, IPCA
    - Reservas internacionais
    - E muito mais...
    
    Documentação: https://dadosabertos.bcb.gov.br/
    
    Séries disponíveis:
    - 432: SELIC (Meta)
    - 1: Dólar comercial (compra)
    - 21619: Euro
    - 4380: PIB mensal
    - 24369: Taxa de desemprego
    
    Example:
        >>> extractor = BacenExtractor()
        >>> df = extractor.extract({'series_id': 432, 'days': 365})  # SELIC último ano
    """
    
    BASE_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{series_id}/dados"
    
    SERIES_NAMES = {
        432: 'SELIC',
        1: 'DOLAR_COMERCIAL',
        21619: 'EURO',
        4380: 'PIB_MENSAL',
        24369: 'DESEMPREGO'
    }
    
    def extract(self, source_config: Dict[str, Any]) -> pd.DataFrame:
        """
        Extrai série temporal do Bacen.
        
        Args:
            source_config: Deve conter 'series_id' e opcionalmente 'days'
            
        Returns:
            DataFrame com dados extraídos
        """
        series_id = source_config.get('series_id')
        if not series_id:
            raise ValueError("'series_id' é obrigatório em source_config")
        
        days = source_config.get('days', 365)
        return self.extract_series(series_id, days=days)
    
    def extract_series(
        self,
        series_id: int,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        days: Optional[int] = None
    ) -> pd.DataFrame:
        """
        Extrai série temporal do Bacen.
        
        Args:
            series_id: ID da série (ex: 432 = SELIC)
            start_date: Data inicial (formato: DD/MM/YYYY)
            end_date: Data final (formato: DD/MM/YYYY)
            days: Alternativa: últimos N dias
            
        Returns:
            DataFrame com colunas: date, indicator, value, source
        """
        series_name = self.SERIES_NAMES.get(series_id, f"SERIES_{series_id}")
        self._start_extraction(f"Bacen {series_name}")
        
        # Se days especificado, calcula start_date
        if days:
            end_dt = datetime.now()
            start_dt = end_dt - timedelta(days=days)
            start_date = start_dt.strftime('%d/%m/%Y')
            end_date = end_dt.strftime('%d/%m/%Y')
        
        url = self.BASE_URL.format(series_id=series_id)
        params = {}
        
        if start_date:
            params['dataInicial'] = start_date
        if end_date:
            params['dataFinal'] = end_date
        
        logger.info(f"Fetching Bacen series {series_id} ({series_name}): {url}")
        
        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            records = []
            for item in data:
                date_str = item['data']  # Format: DD/MM/YYYY
                date = datetime.strptime(date_str, '%d/%m/%Y')
                
                records.append({
                    'date': date,
                    'indicator': series_name,
                    'value': float(item['valor']),
                    'source': 'Bacen'
                })
            
            df = pd.DataFrame(records)
            df = df.sort_values('date').reset_index(drop=True)
            
            self._end_extraction(df)
            logger.info(f"Successfully extracted {len(df)} records from Bacen series {series_id}")
            return df
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch Bacen series {series_id}: {e}")
            raise ConnectionError(f"Bacen API error: {e}")
    
    def extract_multiple_series(
        self,
        series_ids: List[int],
        days: int = 365
    ) -> pd.DataFrame:
        """
        Extrai múltiplas séries do Bacen e combina em um DataFrame.
        
        Args:
            series_ids: Lista de IDs de séries
            days: Últimos N dias
            
        Returns:
            DataFrame combinado com todas as séries
        """
        all_dfs = []
        
        for series_id in series_ids:
            df = self.extract_series(series_id, days=days)
            all_dfs.append(df)
            time.sleep(0.5)  # Rate limiting (seja gentil com API pública!)
        
        combined_df = pd.concat(all_dfs, ignore_index=True)
        return combined_df


class AlphaVantageExtractor(BaseExtractor):
    """
    Extrator de dados do Alpha Vantage (alternativa ao Yahoo Finance).
    
    API GRATUITA: 500 requests/dia (25 req/dia para intraday).
    
    Cadastre-se em: https://www.alphavantage.co/support/#api-key
    
    Funções disponíveis:
    - TIME_SERIES_DAILY: Preços diários
    - TIME_SERIES_INTRADAY: Intraday
    - GLOBAL_QUOTE: Cotação atual
    
    Example:
        >>> extractor = AlphaVantageExtractor(config={'api_key': 'YOUR_KEY'})
        >>> df = extractor.extract({'symbol': 'PETR4.SA', 'outputsize': 'compact'})
    """
    
    BASE_URL = "https://www.alphavantage.co/query"
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Args:
            config: Deve conter 'api_key'
        """
        super().__init__(config)
        self.api_key = self.config.get('api_key') if self.config else None
        if not self.api_key:
            raise ValueError("'api_key' is required. Get free key at: https://www.alphavantage.co/support/#api-key")
    
    def extract(self, source_config: Dict[str, Any]) -> pd.DataFrame:
        """
        Extrai série temporal daily do Alpha Vantage.
        
        Args:
            source_config: Deve conter 'symbol' e opcionalmente 'outputsize'
            
        Returns:
            DataFrame com dados extraídos
        """
        symbol = source_config.get('symbol')
        if not symbol:
            raise ValueError("'symbol' é obrigatório em source_config")
        
        outputsize = source_config.get('outputsize', 'compact')
        return self.extract_daily(symbol, outputsize)
    
    def extract_daily(
        self,
        symbol: str,
        outputsize: str = "compact"
    ) -> pd.DataFrame:
        """
        Extrai série temporal diária (TIME_SERIES_DAILY).
        
        Args:
            symbol: Ticker (ex: "PETR4.SA" para B3)
            outputsize: "compact" (100 dias) ou "full" (20+ anos)
            
        Returns:
            DataFrame com colunas: date, ticker, open, high, low, close, volume
        """
        self._start_extraction(f"Alpha Vantage {symbol}")
        
        params = {
            'function': 'TIME_SERIES_DAILY',
            'symbol': symbol,
            'outputsize': outputsize,
            'apikey': self.api_key
        }
        
        logger.info(f"Fetching {symbol} from Alpha Vantage")
        
        try:
            response = requests.get(self.BASE_URL, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            # Check for API errors
            if "Error Message" in data:
                raise ValueError(f"Alpha Vantage error: {data['Error Message']}")
            
            if "Note" in data:
                raise ValueError(f"Alpha Vantage rate limit: {data['Note']}")
            
            # Parse time series
            time_series = data.get('Time Series (Daily)', {})
            
            records = []
            for date_str, values in time_series.items():
                records.append({
                    'date': datetime.strptime(date_str, '%Y-%m-%d'),
                    'ticker': symbol,
                    'open': float(values['1. open']),
                    'high': float(values['2. high']),
                    'low': float(values['3. low']),
                    'close': float(values['4. close']),
                    'volume': int(values['5. volume']),
                    'source': 'Alpha Vantage'
                })
            
            df = pd.DataFrame(records)
            df = df.sort_values('date').reset_index(drop=True)
            
            self._end_extraction(df)
            logger.info(f"Successfully extracted {len(df)} records for {symbol}")
            return df
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch from Alpha Vantage: {e}")
            raise ConnectionError(f"Alpha Vantage API error: {e}")
