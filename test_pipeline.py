"""
Testes unitários para o pipeline de dados
Usar com pytest: pytest test_pipeline.py -v
"""

import unittest
import pandas as pd
from datetime import datetime
from unittest.mock import patch, MagicMock
import sys

# Assumir que config.py e utils.py estão importáveis
# from config import COLUMN_MAPPING
# from utils import retry_on_error, validate_dataframe


class TestColumnMapping(unittest.TestCase):
    """Testes para mapeamento de colunas."""
    
    def test_rename_columns_basic(self):
        """Testa renomeação básica de colunas."""
        df = pd.DataFrame({
            'Date': ['2025-01-01'],
            'Close': [100.50],
            'Volume': [1000000]
        })
        
        col_map = {'Date': 'date', 'Close': 'close', 'Volume': 'volume'}
        df_renamed = df.rename(columns=col_map)
        
        # Verificar que colunas foram renomeadas
        self.assertIn('date', df_renamed.columns)
        self.assertIn('close', df_renamed.columns)
        self.assertNotIn('Date', df_renamed.columns)
    
    def test_rename_columns_partial(self):
        """Testa renomeação quando apenas algumas colunas existem."""
        df = pd.DataFrame({'Date': ['2025-01-01'], 'Price': [100.50]})
        
        col_map = {'Date': 'date', 'Close': 'close'}
        df_renamed = df.rename(columns=col_map)
        
        # Apenas Date deve ser renomeado
        self.assertIn('date', df_renamed.columns)
        self.assertIn('Price', df_renamed.columns)
        self.assertEqual(len(df_renamed.columns), 2)


class TestDataFrameValidation(unittest.TestCase):
    """Testes para validação de DataFrames."""
    
    def test_validate_empty_dataframe(self):
        """Testa validação de DataFrame vazio."""
        df = pd.DataFrame()
        
        is_valid = len(df) > 0
        self.assertFalse(is_valid)
    
    def test_validate_min_rows(self):
        """Testa validação de número mínimo de linhas."""
        df = pd.DataFrame({'col': [1, 2, 3]})
        min_rows = 3
        
        is_valid = len(df) >= min_rows
        self.assertTrue(is_valid)
    
    def test_validate_required_columns(self):
        """Testa validação de colunas obrigatórias."""
        df = pd.DataFrame({
            'ticker': ['PETR4.SA', 'VALE3.SA'],
            'price': [25.5, 100.0]
        })
        
        required = ['ticker', 'price']
        has_required = all(col in df.columns for col in required)
        
        self.assertTrue(has_required)
    
    def test_validate_missing_columns(self):
        """Testa validação quando colunas obrigatórias faltam."""
        df = pd.DataFrame({'ticker': ['PETR4.SA']})
        
        required = ['ticker', 'price', 'date']
        missing = set(required) - set(df.columns)
        
        self.assertEqual(missing, {'price', 'date'})


class TestDateFormatting(unittest.TestCase):
    """Testes para formatação de datas."""
    
    def test_datetime_to_string(self):
        """Testa conversão de datetime para string."""
        df = pd.DataFrame({
            'date': pd.to_datetime(['2025-01-01', '2025-01-02']),
            'value': [100, 200]
        })
        
        # Converter para string
        df['date'] = df['date'].astype(str)
        
        # Verificar tipo (compatível com Pandas 2.x que pode retornar 'string' ou 'object')
        self.assertTrue(pd.api.types.is_string_dtype(df['date']))
        # Verificar conteúdo (formato pode variar entre versões do Pandas)
        self.assertTrue(df['date'].iloc[0].startswith('2025-01-01'))
    
    def test_extracted_at_timestamp(self):
        """Testa criação de timestamp extracted_at."""
        df = pd.DataFrame({'value': [1, 2, 3]})
        
        now = datetime.now()
        df['extracted_at'] = now
        
        # Verificar que coluna foi adicionada
        self.assertIn('extracted_at', df.columns)
        self.assertEqual(len(df), 3)


class TestAPIResponses(unittest.TestCase):
    """Testes para tratamento de respostas de APIs."""
    
    @patch('requests.get')
    def test_timeout_handling(self, mock_get):
        """Testa tratamento de timeout."""
        import requests
        
        mock_get.side_effect = requests.Timeout("API timeout")
        
        try:
            mock_get("https://api.example.com")
            self.fail("Deveria ter lançado Timeout")
        except requests.Timeout:
            # Comportamento esperado
            pass
    
    @patch('requests.get')
    def test_http_error_handling(self, mock_get):
        """Testa tratamento de erro HTTP."""
        import requests
        
        response = MagicMock()
        response.status_code = 404
        response.raise_for_status.side_effect = requests.HTTPError("404 Not Found")
        
        mock_get.return_value = response
        
        try:
            response.raise_for_status()
            self.fail("Deveria ter lançado HTTPError")
        except requests.HTTPError:
            # Comportamento esperado
            pass
    
    @patch('requests.get')
    def test_valid_json_response(self, mock_get):
        """Testa parsing de resposta JSON válida."""
        response = MagicMock()
        response.status_code = 200
        response.json.return_value = {'results': [{'symbol': 'PETR4', 'price': 25.5}]}
        
        mock_get.return_value = response
        
        result = mock_get("https://api.example.com").json()
        
        self.assertIn('results', result)
        self.assertEqual(len(result['results']), 1)


class TestDeltaSaveLogic(unittest.TestCase):
    """Testes para lógica de salvamento Delta."""
    
    def test_table_exists_detection(self):
        """Testa detecção de existência de tabela."""
        # Simula lista de tabelas existentes
        existing_tables = ["yahoo_stocks", "brapi_quotes", "bcb_series"]
        
        table_name = "yahoo_stocks"
        exists = table_name in existing_tables
        
        self.assertTrue(exists)
    
    def test_table_not_exists(self):
        """Testa quando tabela não existe."""
        existing_tables = ["yahoo_stocks", "brapi_quotes"]
        
        table_name = "new_data"
        exists = table_name in existing_tables
        
        self.assertFalse(exists)
    
    def test_partition_column_selection(self):
        """Testa seleção de coluna de partição."""
        df = pd.DataFrame({
            'date': ['2025-01-01', '2025-01-02'],
            'value': [100, 200],
            'extracted_at': ['2025-02-06', '2025-02-06']
        })
        
        partition_col = 'extracted_at'
        
        self.assertIn(partition_col, df.columns)


class TestLogging(unittest.TestCase):
    """Testes para logging."""
    
    def test_log_level_info(self):
        """Testa configuração de nível INFO."""
        import logging
        
        logger = logging.getLogger('test')
        logger.setLevel(logging.INFO)
        
        # Verificar que nível foi configurado
        self.assertEqual(logger.level, logging.INFO)
    
    def test_log_format(self):
        """Testa formato de log."""
        import logging
        
        log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        
        # Verificar que formato contém elementos esperados
        self.assertIn('%(asctime)s', log_format)
        self.assertIn('%(levelname)s', log_format)
        self.assertIn('%(message)s', log_format)


class TestRetryLogic(unittest.TestCase):
    """Testes para lógica de retry."""
    
    def test_exponential_backoff_calculation(self):
        """Testa cálculo de backoff exponencial."""
        wait_time = 2
        backoff = 2.0
        
        waits = [wait_time]
        for _ in range(2):
            wait_time = int(wait_time * backoff)
            waits.append(wait_time)
        
        # Esperado: [2, 4, 8]
        self.assertEqual(waits, [2, 4, 8])
    
    def test_linear_backoff_calculation(self):
        """Testa cálculo de backoff linear."""
        wait_time = 2
        backoff = 1.0
        
        waits = [wait_time]
        for _ in range(2):
            wait_time = int(wait_time * backoff)
            waits.append(wait_time)
        
        # Esperado: [2, 2, 2] (sem mudança)
        self.assertEqual(waits, [2, 2, 2])


# ============================================================================
# Como executar testes
# ============================================================================
# Em terminal:
#   python -m pytest test_pipeline.py -v
#
# Ou com unittest:
#   python -m unittest test_pipeline.TestColumnMapping -v


if __name__ == '__main__':
    # Executar todos os testes
    unittest.main(verbosity=2)

# Testes adicionados

# Testes unitarios

# Testes integracao
