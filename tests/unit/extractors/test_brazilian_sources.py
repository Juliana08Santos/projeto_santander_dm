"""
Testes Unitários para Brazilian Data Sources Extractors
========================================================

Testa extratores de dados brasileiros reais:
- IBGEExtractor (IPCA, PIB)
- BacenExtractor (SELIC, Dólar, Euro)
- AlphaVantageExtractor

Usa mocks para APIs externas (evita dependência de rede).
"""

import pytest
import pandas as pd
from datetime import datetime
from unittest.mock import patch, Mock
import requests

from src.ingestion.extractors.brazilian_sources import (
    IBGEExtractor,
    BacenExtractor,
    AlphaVantageExtractor
)


class TestIBGEExtractor:
    """Testes para IBGEExtractor"""
    
    @pytest.fixture
    def ibge_extractor(self):
        """Fixture: cria instância do extractor"""
        return IBGEExtractor()
    
    @pytest.fixture
    def mock_ipca_response(self):
        """Mock da resposta da API IBGE para IPCA"""
        return [{
            'resultados': [{
                'series': [{
                    'serie': {
                        '202301': '0.53',
                        '202302': '0.84',
                        '202303': '0.71',
                        '202304': '0.61',
                        '202305': '0.23',
                        '202306': '-0.08',
                        '202307': '0.12',
                        '202308': '0.23',
                        '202309': '0.26',
                        '202310': '0.24',
                        '202311': '0.28',
                        '202312': '0.56'
                    }
                }]
            }]
        }]
    
    @pytest.fixture
    def mock_pib_response(self):
        """Mock da resposta da API IBGE para PIB"""
        return [{
            'resultados': [{
                'series': [{
                    'serie': {
                        '202301': '2.2',
                        '202302': '1.9',
                        '202303': '2.5',
                        '202304': '3.0'
                    }
                }]
            }]
        }]
    
    def test_extract_ipca_success(self, ibge_extractor, mock_ipca_response):
        """Testa extração bem-sucedida do IPCA"""
        with patch('requests.get') as mock_get:
            # Setup mock
            mock_response = Mock()
            mock_response.json.return_value = mock_ipca_response
            mock_response.raise_for_status.return_value = None
            mock_get.return_value = mock_response
            
            # Execute
            df = ibge_extractor.extract_ipca(periods=-12)
            
            # Asserts
            assert isinstance(df, pd.DataFrame)
            assert len(df) == 12
            assert list(df.columns) == ['date', 'indicator', 'value', 'source']
            assert df['indicator'].iloc[0] == 'IPCA'
            assert df['source'].iloc[0] == 'IBGE'
            assert df['value'].iloc[0] == 0.53
            
            # Verifica ordenação por data
            assert df['date'].is_monotonic_increasing
    
    def test_extract_ipca_with_missing_values(self, ibge_extractor):
        """Testa IPCA com valores ausentes ('...')"""
        mock_response = [{
            'resultados': [{
                'series': [{
                    'serie': {
                        '202301': '0.53',
                        '202302': '...',  # Valor ausente
                        '202303': '0.71'
                    }
                }]
            }]
        }]
        
        with patch('requests.get') as mock_get:
            mock_obj = Mock()
            mock_obj.json.return_value = mock_response
            mock_obj.raise_for_status.return_value = None
            mock_get.return_value = mock_obj
            
            df = ibge_extractor.extract_ipca(periods=-3)
            
            assert len(df) == 3
            assert pd.isna(df.loc[df['date'] == datetime(2023, 2, 1), 'value'].iloc[0])
    
    def test_extract_pib_success(self, ibge_extractor, mock_pib_response):
        """Testa extração bem-sucedida do PIB"""
        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.json.return_value = mock_pib_response
            mock_response.raise_for_status.return_value = None
            mock_get.return_value = mock_response
            
            df = ibge_extractor.extract_pib(periods=-4)
            
            assert isinstance(df, pd.DataFrame)
            assert len(df) == 4
            assert df['indicator'].iloc[0] == 'PIB'
            assert df['source'].iloc[0] == 'IBGE'
    
    def test_extract_api_error(self, ibge_extractor):
        """Testa comportamento quando API retorna erro"""
        with patch('requests.get') as mock_get:
            mock_get.side_effect = requests.exceptions.RequestException("API error")
            
            with pytest.raises(ConnectionError, match="IBGE API error"):
                ibge_extractor.extract_ipca(periods=-12)
    
    def test_extract_timeout(self, ibge_extractor):
        """Testa comportamento quando API timeout"""
        with patch('requests.get') as mock_get:
            mock_get.side_effect = requests.exceptions.Timeout("Timeout")
            
            with pytest.raises(ConnectionError):
                ibge_extractor.extract_ipca(periods=-12)
    
    def test_extract_metadata(self, ibge_extractor, mock_ipca_response):
        """Testa se metadata é preenchido corretamente"""
        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.json.return_value = mock_ipca_response
            mock_response.raise_for_status.return_value = None
            mock_get.return_value = mock_response
            
            df = ibge_extractor.extract_ipca(periods=-12)
            metadata = ibge_extractor.get_metadata()
            
            assert metadata['extractor_type'] == 'IBGEExtractor'
            assert metadata['records_extracted'] == 12
            assert metadata['extraction_timestamp'] is not None
            assert metadata['extraction_duration_seconds'] >= 0  # Pode ser 0 em mocks muito rápidos


class TestBacenExtractor:
    """Testes para BacenExtractor"""
    
    @pytest.fixture
    def bacen_extractor(self):
        """Fixture: cria instância do extractor"""
        return BacenExtractor()
    
    @pytest.fixture
    def mock_selic_response(self):
        """Mock da resposta da API Bacen para SELIC"""
        return [
            {'data': '01/01/2023', 'valor': '13.75'},
            {'data': '02/01/2023', 'valor': '13.75'},
            {'data': '03/01/2023', 'valor': '13.75'},
            {'data': '04/01/2023', 'valor': '14.00'},
            {'data': '05/01/2023', 'valor': '14.00'}
        ]
    
    def test_extract_series_success(self, bacen_extractor, mock_selic_response):
        """Testa extração bem-sucedida de série do Bacen"""
        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.json.return_value = mock_selic_response
            mock_response.raise_for_status.return_value = None
            mock_get.return_value = mock_response
            
            df = bacen_extractor.extract_series(432, days=5)
            
            assert isinstance(df, pd.DataFrame)
            assert len(df) == 5
            assert list(df.columns) == ['date', 'indicator', 'value', 'source']
            assert df['indicator'].iloc[0] == 'SELIC'
            assert df['source'].iloc[0] == 'Bacen'
            assert df['value'].iloc[0] == 13.75
    
    def test_extract_series_with_date_range(self, bacen_extractor, mock_selic_response):
        """Testa extração com range de datas específico"""
        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.json.return_value = mock_selic_response
            mock_response.raise_for_status.return_value = None
            mock_get.return_value = mock_response
            
            df = bacen_extractor.extract_series(
                series_id=432,
                start_date='01/01/2023',
                end_date='05/01/2023'
            )
            
            assert len(df) == 5
            assert df['date'].min() == datetime(2023, 1, 1)
    
    def test_extract_multiple_series(self, bacen_extractor, mock_selic_response):
        """Testa extração de múltiplas séries"""
        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.json.return_value = mock_selic_response
            mock_response.raise_for_status.return_value = None
            mock_get.return_value = mock_response
            
            with patch('time.sleep'):  # Skip rate limiting delay in tests
                df = bacen_extractor.extract_multiple_series([432, 1], days=5)
            
            assert isinstance(df, pd.DataFrame)
            assert len(df) == 10  # 5 records x 2 series
    
    def test_series_name_mapping(self, bacen_extractor):
        """Testa mapeamento de IDs para nomes de séries"""
        assert bacen_extractor.SERIES_NAMES[432] == 'SELIC'
        assert bacen_extractor.SERIES_NAMES[1] == 'DOLAR_COMERCIAL'
        assert bacen_extractor.SERIES_NAMES[21619] == 'EURO'
    
    def test_api_error_handling(self, bacen_extractor):
        """Testa tratamento de erro da API"""
        with patch('requests.get') as mock_get:
            mock_get.side_effect = requests.exceptions.RequestException("API error")
            
            with pytest.raises(ConnectionError, match="Bacen API error"):
                bacen_extractor.extract_series(432, days=5)


class TestAlphaVantageExtractor:
    """Testes para AlphaVantageExtractor"""
    
    @pytest.fixture
    def alpha_extractor(self):
        """Fixture: cria instância do extractor"""
        return AlphaVantageExtractor(config={'api_key': 'TEST_API_KEY'})
    
    @pytest.fixture
    def mock_daily_response(self):
        """Mock da resposta da API Alpha Vantage"""
        return {
            'Time Series (Daily)': {
                '2023-01-05': {
                    '1. open': '38.50',
                    '2. high': '39.20',
                    '3. low': '38.30',
                    '4. close': '39.00',
                    '5. volume': '15000000'
                },
                '2023-01-04': {
                    '1. open': '38.00',
                    '2. high': '38.80',
                    '3. low': '37.90',
                    '4. close': '38.50',
                    '5. volume': '12000000'
                },
                '2023-01-03': {
                    '1. open': '37.50',
                    '2. high': '38.10',
                    '3. low': '37.40',
                    '4. close': '38.00',
                    '5. volume': '10000000'
                }
            }
        }
    
    def test_initialization_without_api_key(self):
        """Testa que API key é obrigatória"""
        with pytest.raises(ValueError, match="'api_key' is required"):
            AlphaVantageExtractor()
    
    def test_extract_daily_success(self, alpha_extractor, mock_daily_response):
        """Testa extração bem-sucedida de dados diários"""
        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.json.return_value = mock_daily_response
            mock_response.raise_for_status.return_value = None
            mock_get.return_value = mock_response
            
            df = alpha_extractor.extract_daily('PETR4.SA', outputsize='compact')
            
            assert isinstance(df, pd.DataFrame)
            assert len(df) == 3
            assert list(df.columns) == ['date', 'ticker', 'open', 'high', 'low', 'close', 'volume', 'source']
            assert df['ticker'].iloc[0] == 'PETR4.SA'
            assert df['source'].iloc[0] == 'Alpha Vantage'
            assert df['close'].iloc[0] == 38.00  # Ordenado por data (mais antigo primeiro)
    
    def test_api_error_message(self, alpha_extractor):
        """Testa tratamento de mensagem de erro da API"""
        mock_response_error = {
            'Error Message': 'Invalid API call'
        }
        
        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.json.return_value = mock_response_error
            mock_response.raise_for_status.return_value = None
            mock_get.return_value = mock_response
            
            with pytest.raises(ValueError, match="Alpha Vantage error"):
                alpha_extractor.extract_daily('INVALID', outputsize='compact')
    
    def test_rate_limit_note(self, alpha_extractor):
        """Testa tratamento de rate limit"""
        mock_response_limit = {
            'Note': 'Thank you for using Alpha Vantage! Our standard API call frequency is 5 calls per minute.'
        }
        
        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.json.return_value = mock_response_limit
            mock_response.raise_for_status.return_value = None
            mock_get.return_value = mock_response
            
            with pytest.raises(ValueError, match="rate limit"):
                alpha_extractor.extract_daily('PETR4.SA', outputsize='compact')


class TestCSVExtractorPostgreSQLExport:
    """Testa função helper export_postgres_to_csv"""
    
    def test_export_postgres_to_csv_creates_file(self, tmp_path):
        """Testa que função cria arquivo CSV"""
        from src.ingestion.extractors.csv_extractor import export_postgres_to_csv
        
        output_path = tmp_path / "test_export.csv"
        
        with patch('psycopg2.connect') as mock_connect:
            mock_conn = Mock()
            mock_cur = Mock()
            mock_conn.cursor.return_value = mock_cur
            mock_connect.return_value = mock_conn
            
            # Mock file write
            with patch('builtins.open', create=True) as mock_open:
                result = export_postgres_to_csv(
                    'test_table',
                    str(output_path),
                    db_config={'host': 'localhost', 'database': 'test'}
                )
            
            # Verifica que COPY command foi executado
            mock_cur.copy_expert.assert_called_once()
            assert "COPY" in mock_cur.copy_expert.call_args[0][0]


# Testes de integração (requerem APIs reais - skip por padrão)
@pytest.mark.integration
@pytest.mark.skip(reason="Integration tests require internet and real APIs")
class TestBrazilianSourcesIntegration:
    """
    Testes de integração com APIs reais.
    
    Executar com: pytest -v --run-integration
    """
    
    def test_ibge_api_real(self):
        """Testa API IBGE real (requer conexão internet)"""
        extractor = IBGEExtractor()
        df = extractor.extract_ipca(periods=-1)  # Apenas 1 mês
        
        assert not df.empty
        assert 'IPCA' in df['indicator'].values
    
    def test_bacen_api_real(self):
        """Testa API Bacen real (requer conexão internet)"""
        extractor = BacenExtractor()
        df = extractor.extract_series(432, days=1)  # Apenas 1 dia
        
        assert not df.empty
        assert 'SELIC' in df['indicator'].values
