"""
Testes para BCB Extractor

Valida extração de dados do Banco Central do Brasil:
- Conexão com API
- Parsing de dados
- Conversão para formato Kafka
- Error handling
"""

import pytest
import sys
import os
from datetime import datetime, timedelta
import pandas as pd

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.ingestion.extractors.bcb_extractor import BCBExtractor


class TestBCBExtractor:
    """Testes para o extrator do BCB"""
    
    @pytest.fixture
    def extractor(self):
        """Fixture para criar extrator"""
        return BCBExtractor()
    
    def test_initialization(self, extractor):
        """Testa inicialização do extrator"""
        assert extractor is not None
        assert extractor.timeout == 30
        assert extractor.max_retries == 3
        assert len(extractor.series_config) == 4  # selic, ipca, dolar, cdi
    
    def test_fetch_selic(self, extractor):
        """Testa extração da SELIC"""
        # Buscar últimos 10 dias
        end_date = datetime.now()
        start_date = end_date - timedelta(days=10)
        
        df = extractor.fetch_selic(
            start_date=start_date.strftime('%d/%m/%Y'),
            end_date=end_date.strftime('%d/%m/%Y')
        )
        
        # Validações
        assert isinstance(df, pd.DataFrame)
        assert 'data' in df.columns
        assert 'selic' in df.columns
        
        # Verificar tipos
        assert df['data'].dtype == 'datetime64[ns]'
        assert pd.api.types.is_numeric_dtype(df['selic'])
        
        print(f"\n[OK] SELIC extraída: {len(df)} registros")
        print(df.head())
    
    def test_fetch_ipca(self, extractor):
        """Testa extração do IPCA"""
        df = extractor.fetch_ipca(
            start_date='01/01/2026',
            end_date='31/01/2026'
        )
        
        assert isinstance(df, pd.DataFrame)
        assert 'data' in df.columns
        assert 'ipca' in df.columns
        
        print(f"\n[OK] IPCA extraído: {len(df)} registros")
        print(df.head())
    
    def test_fetch_dolar(self, extractor):
        """Testa extração do Dólar PTAX"""
        df = extractor.fetch_dolar(
            start_date='01/02/2026',
            end_date='10/02/2026'
        )
        
        assert isinstance(df, pd.DataFrame)
        assert 'data' in df.columns
        assert 'dolar' in df.columns
        
        print(f"\n[OK] Dólar extraído: {len(df)} registros")
        print(df.head())
    
    def test_fetch_cdi(self, extractor):
        """Testa extração do CDI"""
        df = extractor.fetch_cdi(
            start_date='01/02/2026',
            end_date='10/02/2026'
        )
        
        assert isinstance(df, pd.DataFrame)
        assert 'data' in df.columns
        assert 'cdi' in df.columns
        
        print(f"\n[OK] CDI extraído: {len(df)} registros")
        print(df.head())
    
    def test_fetch_all(self, extractor):
        """Testa extração consolidada de todas as séries"""
        df = extractor.fetch_all(
            start_date='01/01/2026',
            end_date='31/01/2026'
        )
        
        # Validações
        assert isinstance(df, pd.DataFrame)
        assert len(df) > 0
        
        # Verificar todas as colunas
        expected_columns = ['data', 'selic', 'ipca', 'dolar', 'cdi']
        for col in expected_columns:
            assert col in df.columns, f"Coluna {col} não encontrada"
        
        # Verificar que dados estão ordenados
        assert df['data'].is_monotonic_increasing
        
        print(f"\n[OK] Todas as séries extraídas: {len(df)} registros")
        print(df.head())
        print(f"\nColunas: {df.columns.tolist()}")
    
    def test_fetch_last_n_days(self, extractor):
        """Testa extração dos últimos N dias"""
        df = extractor.fetch_last_n_days(days=30)
        
        assert isinstance(df, pd.DataFrame)
        
        # Verificar que dados são recentes
        if len(df) > 0:
            latest_date = df['data'].max()
            days_diff = (datetime.now() - latest_date).days
            assert days_diff <= 35  # Allow some buffer
        
        print(f"\n[OK] Últimos 30 dias: {len(df)} registros")
        print(f"Data mais recente: {df['data'].max() if len(df) > 0 else 'N/A'}")
    
    def test_to_kafka_format(self, extractor):
        """Testa conversão para formato Kafka"""
        # Criar DataFrame de teste
        df_test = pd.DataFrame({
            'data': pd.date_range('2026-01-01', periods=5, freq='D'),
            'selic': [10.75, 10.75, 10.50, 10.50, 10.50],
            'ipca': [0.42, 0.42, 0.38, 0.38, 0.38],
            'dolar': [5.82, 5.85, 5.80, 5.78, 5.83],
            'cdi': [10.65, 10.65, 10.40, 10.40, 10.40]
        })
        
        kafka_records = extractor.to_kafka_format(df_test)
        
        # Validações
        assert isinstance(kafka_records, list)
        assert len(kafka_records) == 5
        
        # Verificar estrutura do primeiro registro
        first_record = kafka_records[0]
        assert 'date' in first_record
        assert 'selic' in first_record
        assert 'ipca' in first_record
        assert 'dolar' in first_record
        assert 'cdi' in first_record
        assert 'source' in first_record
        assert 'timestamp' in first_record
        
        # Verificar tipo source
        assert first_record['source'] == 'bcb_api'
        
        # Verificar que valores são float
        assert isinstance(first_record['selic'], float)
        assert isinstance(first_record['ipca'], float)
        
        print(f"\n[OK] Kafka format: {len(kafka_records)} registros")
        print(f"Exemplo: {kafka_records[0]}")
    
    def test_error_handling_invalid_serie(self, extractor):
        """Testa tratamento de erro para série inválida"""
        with pytest.raises(Exception):
            # Série inexistente
            extractor.fetch_series(
                serie_id=999999,
                start_date='01/01/2026',
                end_date='31/01/2026'
            )
    
    def test_custom_config(self):
        """Testa configuração customizada"""
        custom_config = {
            'selic': 432,
            'ipca': 433
        }
        
        extractor = BCBExtractor(series_config=custom_config, timeout=60)
        
        assert extractor.timeout == 60
        assert len(extractor.series_config) == 2
        assert extractor.series_config['selic'] == 432


class TestBCBIntegration:
    """Testes de integração com API real"""
    
    @pytest.fixture
    def extractor(self):
        return BCBExtractor()
    
    @pytest.mark.integration
    def test_full_pipeline(self, extractor):
        """
        Testa pipeline completo:
        1. Extrair dados
        2. Converter para Kafka format
        3. Validar dados
        """
        # 1. Extrair últimos 7 dias
        df = extractor.fetch_last_n_days(days=7)
        
        assert len(df) > 0, "Nenhum dado extraído"
        
        # 2. Converter para formato Kafka
        kafka_records = extractor.to_kafka_format(df)
        
        assert len(kafka_records) > 0
        
        # 3. Validar cada registro
        for record in kafka_records:
            # Verificar campos obrigatórios
            assert 'date' in record
            assert 'source' in record
            assert 'timestamp' in record
            
            # Verificar valores numéricos
            for field in ['selic', 'ipca', 'dolar', 'cdi']:
                if field in record:
                    assert isinstance(record[field], (int, float))
                    assert record[field] >= 0  # Valores devem ser não-negativos
        
        print(f"\n[OK] Pipeline completo validado: {len(kafka_records)} registros")
        print(f"Exemplo de registro final:")
        print(kafka_records[0])


# Fixtures para skip em caso de API indisponível
@pytest.fixture(scope="session", autouse=True)
def check_bcb_api_available():
    """Verifica se API do BCB está disponível"""
    import requests
    
    try:
        response = requests.get(
            'https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados',
            timeout=5
        )
        if response.status_code != 200:
            pytest.skip("API do BCB indisponível", allow_module_level=True)
    except Exception as e:
        pytest.skip(f"API do BCB indisponível: {e}", allow_module_level=True)


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])
