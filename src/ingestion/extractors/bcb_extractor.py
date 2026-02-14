"""
BCB (Banco Central do Brasil) Data Extractor

Módulo para extração de séries temporais do Banco Central:
- SELIC (taxa básica de juros)
- IPCA (inflação)
- Dólar PTAX (câmbio)
- CDI (taxa interbancária)

API Documentation: https://dadosabertos.bcb.gov.br/dataset/
"""

import requests
import pandas as pd
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, List
import time
from config import SERIES_BCB

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class BCBExtractor:
    """
    Extrator de dados do Banco Central do Brasil
    
    Attributes:
        base_url: URL base da API do BCB
        series_config: Dicionário com mapeamento nome → código da série
        timeout: Timeout para requisições HTTP (segundos)
        max_retries: Número máximo de tentativas em caso de falha
    """
    
    BASE_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{}/dados"
    
    def __init__(
        self,
        series_config: Optional[Dict[str, int]] = None,
        timeout: int = 30,
        max_retries: int = 3
    ):
        """
        Inicializa o extrator BCB
        
        Args:
            series_config: Dicionário {nome: codigo_serie}. Se None, usa SERIES_BCB do config.py
            timeout: Timeout para requisições (segundos)
            max_retries: Número de tentativas em caso de erro
        """
        self.series_config = series_config or SERIES_BCB
        self.timeout = timeout
        self.max_retries = max_retries
        
        logger.info(f"BCBExtractor inicializado com {len(self.series_config)} séries")
    
    def fetch_series(
        self,
        serie_id: int,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Busca dados de uma série temporal do BCB
        
        Args:
            serie_id: Código da série (ex: 432 para SELIC)
            start_date: Data inicial no formato 'DD/MM/YYYY'
            end_date: Data final no formato 'DD/MM/YYYY'
        
        Returns:
            DataFrame com colunas ['data', 'valor']
            
        Raises:
            requests.RequestException: Se todas as tentativas falharem
        """
        url = self.BASE_URL.format(serie_id)
        
        # Parâmetros da requisição
        params = {'formato': 'json'}
        if start_date:
            params['dataInicial'] = start_date
        if end_date:
            params['dataFinal'] = end_date
        
        # Retry logic
        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(f"Requisição BCB série {serie_id} (tentativa {attempt}/{self.max_retries})")
                
                response = requests.get(
                    url,
                    params=params,
                    timeout=self.timeout
                )
                response.raise_for_status()
                
                # Parse JSON
                data = response.json()
                
                if not data:
                    logger.warning(f"Série {serie_id} retornou dados vazios")
                    return pd.DataFrame(columns=['data', 'valor'])
                
                # Convert to DataFrame
                df = pd.DataFrame(data)
                
                # Converter coluna 'valor' para float
                df['valor'] = pd.to_numeric(df['valor'], errors='coerce')
                
                # Converter coluna 'data' para datetime
                df['data'] = pd.to_datetime(df['data'], format='%d/%m/%Y')
                
                logger.info(f"Série {serie_id}: {len(df)} registros extraídos")
                
                return df
                
            except requests.exceptions.Timeout:
                logger.warning(f"Timeout na requisição (tentativa {attempt}/{self.max_retries})")
                if attempt < self.max_retries:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    raise
                    
            except requests.exceptions.RequestException as e:
                logger.error(f"Erro na requisição: {e}")
                if attempt < self.max_retries:
                    time.sleep(2 ** attempt)
                else:
                    raise
    
    def fetch_selic(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Busca taxa SELIC (meta)
        
        Args:
            start_date: Data inicial 'DD/MM/YYYY'
            end_date: Data final 'DD/MM/YYYY'
            
        Returns:
            DataFrame com colunas ['data', 'selic']
        """
        serie_id = self.series_config.get('selic', 432)
        df = self.fetch_series(serie_id, start_date, end_date)
        df = df.rename(columns={'valor': 'selic'})
        return df
    
    def fetch_ipca(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Busca IPCA (inflação)
        
        Args:
            start_date: Data inicial 'DD/MM/YYYY'
            end_date: Data final 'DD/MM/YYYY'
            
        Returns:
            DataFrame com colunas ['data', 'ipca']
        """
        serie_id = self.series_config.get('ipca', 433)
        df = self.fetch_series(serie_id, start_date, end_date)
        df = df.rename(columns={'valor': 'ipca'})
        return df
    
    def fetch_dolar(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Busca Dólar PTAX (compra)
        
        Args:
            start_date: Data inicial 'DD/MM/YYYY'
            end_date: Data final 'DD/MM/YYYY'
            
        Returns:
            DataFrame com colunas ['data', 'dolar']
        """
        serie_id = self.series_config.get('dolar_ptax', 1)
        df = self.fetch_series(serie_id, start_date, end_date)
        df = df.rename(columns={'valor': 'dolar'})
        return df
    
    def fetch_cdi(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Busca taxa CDI
        
        Args:
            start_date: Data inicial 'DD/MM/YYYY'
            end_date: Data final 'DD/MM/YYYY'
            
        Returns:
            DataFrame com colunas ['data', 'cdi']
        """
        serie_id = self.series_config.get('cdi', 12)
        df = self.fetch_series(serie_id, start_date, end_date)
        df = df.rename(columns={'valor': 'cdi'})
        return df
    
    def fetch_all(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Busca todas as séries configuradas e faz merge por data
        
        Args:
            start_date: Data inicial 'DD/MM/YYYY'
            end_date: Data final 'DD/MM/YYYY'
            
        Returns:
            DataFrame consolidado com todas as séries
            Colunas: ['data', 'selic', 'ipca', 'dolar', 'cdi']
        """
        logger.info("Iniciando extração de todas as séries BCB")
        
        # Buscar cada série
        df_selic = self.fetch_selic(start_date, end_date)
        df_ipca = self.fetch_ipca(start_date, end_date)
        df_dolar = self.fetch_dolar(start_date, end_date)
        df_cdi = self.fetch_cdi(start_date, end_date)
        
        # Merge por data (outer join para manter todos os registros)
        df_consolidated = df_selic
        
        for df, name in [
            (df_ipca, 'ipca'),
            (df_dolar, 'dolar'),
            (df_cdi, 'cdi')
        ]:
            df_consolidated = df_consolidated.merge(
                df,
                on='data',
                how='outer'
            )
        
        # Ordenar por data
        df_consolidated = df_consolidated.sort_values('data')
        
        # Fill NaN com forward fill (assume valor anterior)
        df_consolidated = df_consolidated.fillna(method='ffill')
        
        logger.info(f"Extração completa: {len(df_consolidated)} registros consolidados")
        
        return df_consolidated
    
    def fetch_last_n_days(self, days: int = 30) -> pd.DataFrame:
        """
        Busca dados dos últimos N dias
        
        Args:
            days: Número de dias para buscar (padrão: 30)
            
        Returns:
            DataFrame consolidado com todas as séries
        """
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # Formatar datas no padrão BCB (DD/MM/YYYY)
        start_str = start_date.strftime('%d/%m/%Y')
        end_str = end_date.strftime('%d/%m/%Y')
        
        logger.info(f"Buscando dados dos últimos {days} dias ({start_str} a {end_str})")
        
        return self.fetch_all(start_str, end_str)
    
    def to_kafka_format(self, df: pd.DataFrame) -> List[Dict]:
        """
        Converte DataFrame para formato JSON (lista de dicts) para Kafka
        
        Args:
            df: DataFrame com séries BCB
            
        Returns:
            Lista de dicionários no formato:
            [
                {
                    'date': '2026-02-12',
                    'selic': 10.75,
                    'ipca': 0.42,
                    'dolar': 5.82,
                    'cdi': 10.65,
                    'source': 'bcb_api',
                    'timestamp': '2026-02-12T15:30:00'
                }
            ]
        """
        records = []
        
        for _, row in df.iterrows():
            record = {
                'date': row['data'].strftime('%Y-%m-%d'),
                'selic': float(row.get('selic', 0)),
                'ipca': float(row.get('ipca', 0)),
                'dolar': float(row.get('dolar', 0)),
                'cdi': float(row.get('cdi', 0)),
                'source': 'bcb_api',
                'timestamp': datetime.now().isoformat()
            }
            records.append(record)
        
        return records


def main():
    """
    Exemplo de uso do BCBExtractor
    """
    # Inicializar extrator
    extractor = BCBExtractor()
    
    # Exemplo 1: Buscar últimos 30 dias
    print("\n=== Últimos 30 dias ===")
    df_recent = extractor.fetch_last_n_days(days=30)
    print(df_recent.head())
    print(f"\nTotal de registros: {len(df_recent)}")
    
    # Exemplo 2: Buscar período específico
    print("\n=== Janeiro 2026 ===")
    df_january = extractor.fetch_all(
        start_date='01/01/2026',
        end_date='31/01/2026'
    )
    print(df_january.head())
    
    # Exemplo 3: Converter para formato Kafka
    print("\n=== Formato Kafka (primeiros 3 registros) ===")
    kafka_records = extractor.to_kafka_format(df_recent)
    for record in kafka_records[:3]:
        print(record)
    
    # Estatísticas
    print("\n=== Estatísticas ===")
    print(df_recent.describe())


if __name__ == '__main__':
    main()
