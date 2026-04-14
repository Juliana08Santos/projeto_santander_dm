# Prompt 01: Yahoo Finance Extrator com 99% de Confiabilidade

## Contexto
O extrator atual de Yahoo Finance tem taxa de sucesso de ~98%. Precisamos melhorar para 99%+ implementando retry inteligente, circuit breaker e validação robusta.

## Problema Atual
```python
# src/ingestion/extractors/api_extractor.py
# Implementação atual tem falhas em:
# 1. Não trata rate limiting da API
# 2. Sem retry exponencial
# 3. Validação de dados incompleta
# 4. Sem circuit breaker para falhas consecutivas
```

## Objetivo
Implementar um extrator enterprise-grade com:
- ✅ Retry com exponential backoff (3 tentativas)
- ✅ Circuit breaker (5 falhas consecutivas)
- ✅ Rate limiting respeitado (2000 req/hour)
- ✅ Validação completa de schema com Pydantic
- ✅ Métricas detalhadas (tempo de resposta, taxa de erro)
- ✅ Cache local para dados recentes (5 min TTL)

## Implementação Esperada

```python
from tenacity import retry, stop_after_attempt, wait_exponential
from pydantic import BaseModel, Field, validator
from circuitbreaker import circuit
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Optional
import yfinance as yf
from ..utils.helpers import cache_result
from ..monitoring.metrics import track_api_call

class StockData(BaseModel):
    """Schema validado para dados de ações"""
    ticker: str = Field(..., min_length=1, max_length=10)
    timestamp: datetime
    open: float = Field(..., gt=0)
    high: float = Field(..., gt=0)
    low: float = Field(..., gt=0)
    close: float = Field(..., gt=0)
    volume: int = Field(..., ge=0)
    
    @validator('high')
    def high_must_be_highest(cls, v, values):
        if 'low' in values and v < values['low']:
            raise ValueError('High must be >= low')
        return v

class YahooFinanceExtractor:
    """Extrator robusto de Yahoo Finance com 99%+ confiabilidade"""
    
    MAX_RETRIES = 3
    MAX_FAILURES = 5
    RATE_LIMIT_PER_HOUR = 2000
    CACHE_TTL_SECONDS = 300  # 5 minutos
    
    def __init__(self):
        self.failure_count = 0
        self.request_count = 0
        self.start_time = datetime.now()
    
    @circuit(failure_threshold=MAX_FAILURES, recovery_timeout=60)
    @retry(
        stop=stop_after_attempt(MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    @track_api_call(source="yahoo_finance")
    @cache_result(ttl=CACHE_TTL_SECONDS)
    def extract_stock_data(self, ticker: str, period: str = "1d") -> List[StockData]:
        """
        Extrai dados de ações com retry e validação.
        
        Args:
            ticker: Símbolo da ação (ex: PETR4.SA)
            period: Período de extração (1d, 5d, 1mo, etc)
            
        Returns:
            Lista de StockData validados
            
        Raises:
            ValueError: Se ticker inválido ou dados não validados
            ConnectionError: Se API indisponível após retries
        """
        # Rate limiting
        self._check_rate_limit()
        
        try:
            # Extração
            stock = yf.Ticker(ticker)
            df = stock.history(period=period)
            
            if df.empty:
                raise ValueError(f"Sem dados para ticker {ticker}")
            
            # Validação e conversão
            validated_data = []
            for timestamp, row in df.iterrows():
                try:
                    stock_data = StockData(
                        ticker=ticker,
                        timestamp=timestamp,
                        open=float(row['Open']),
                        high=float(row['High']),
                        low=float(row['Low']),
                        close=float(row['Close']),
                        volume=int(row['Volume'])
                    )
                    validated_data.append(stock_data)
                except Exception as e:
                    # Log mas continua processamento
                    logger.warning(f"Validação falhou para {ticker} em {timestamp}: {e}")
                    continue
            
            # Mínimo de dados válidos
            if len(validated_data) / len(df) < 0.95:  # 95% dos dados devem ser válidos
                raise ValueError(f"Taxa de validação baixa: {len(validated_data)}/{len(df)}")
            
            self.failure_count = 0  # Reset em sucesso
            return validated_data
            
        except Exception as e:
            self.failure_count += 1
            logger.error(f"Falha na extração de {ticker}: {e}")
            raise
    
    def _check_rate_limit(self):
        """Verifica se está dentro do rate limit"""
        elapsed_hours = (datetime.now() - self.start_time).total_seconds() / 3600
        if elapsed_hours < 1 and self.request_count >= self.RATE_LIMIT_PER_HOUR:
            sleep_time = 3600 - (datetime.now() - self.start_time).total_seconds()
            logger.warning(f"Rate limit atingido. Aguardando {sleep_time}s")
            time.sleep(sleep_time)
            self.request_count = 0
            self.start_time = datetime.now()
        
        self.request_count += 1
```

## Métricas a Adicionar

```python
# src/monitoring/metrics.py
from prometheus_client import Counter, Histogram, Gauge

yahoo_finance_requests = Counter(
    'yahoo_finance_requests_total',
    'Total de requests para Yahoo Finance',
    ['ticker', 'status']
)

yahoo_finance_latency = Histogram(
    'yahoo_finance_latency_seconds',
    'Latência de requests Yahoo Finance',
    ['ticker']
)

yahoo_finance_validation_rate = Gauge(
    'yahoo_finance_validation_rate',
    'Taxa de validação de dados',
    ['ticker']
)
```

## Testes Necessários

```python
# tests/integration/test_yahoo_finance_extractor.py
import pytest
from unittest.mock import patch, Mock
from src.ingestion.extractors.api_extractor import YahooFinanceExtractor

def test_extract_stock_data_success():
    """Teste de extração bem-sucedida"""
    extractor = YahooFinanceExtractor()
    data = extractor.extract_stock_data("PETR4.SA", period="1d")
    
    assert len(data) > 0
    assert all(isinstance(d, StockData) for d in data)
    assert all(d.ticker == "PETR4.SA" for d in data)

def test_extract_with_retry():
    """Teste de retry em falha temporária"""
    extractor = YahooFinanceExtractor()
    
    with patch('yfinance.Ticker') as mock_ticker:
        # Primeira chamada falha, segunda sucesso
        mock_ticker.side_effect = [
            ConnectionError("Timeout"),
            Mock(history=lambda period: pd.DataFrame({...}))
        ]
        
        data = extractor.extract_stock_data("PETR4.SA")
        assert len(data) > 0

def test_circuit_breaker():
    """Teste de circuit breaker após múltiplas falhas"""
    extractor = YahooFinanceExtractor()
    
    # Simular 5 falhas consecutivas
    for _ in range(5):
        with pytest.raises(Exception):
            extractor.extract_stock_data("INVALID")
    
    # Próxima chamada deve abrir o circuit
    with pytest.raises(CircuitBreakerError):
        extractor.extract_stock_data("PETR4.SA")

def test_validation_failure():
    """Teste de falha de validação"""
    extractor = YahooFinanceExtractor()
    
    # Dados inválidos (high < low)
    with pytest.raises(ValueError):
        StockData(
            ticker="TEST",
            timestamp=datetime.now(),
            open=100,
            high=90,  # Inválido: menor que low
            low=95,
            close=98,
            volume=1000
        )
```

## Checklist de Implementação

- [ ] Implementar retry com tenacity
- [ ] Adicionar circuit breaker com pybreaker
- [ ] Criar schema Pydantic com validações
- [ ] Implementar rate limiting
- [ ] Adicionar cache com TTL
- [ ] Exportar métricas para Prometheus
- [ ] Escrever testes de integração
- [ ] Documentar API e exemplos de uso
- [ ] Testar com 100+ tickers diferentes
- [ ] Validar taxa de sucesso 99%+

## Resultado Esperado

- ✅ Taxa de sucesso: 99.5%+
- ✅ Latência média: <500ms
- ✅ Taxa de validação: 100%
- ✅ Cobertura de testes: 95%+
- ✅ Documentação completa

## Próximo Prompt

Após completar, prosseguir para **[prompt_02_bcb_api.md](prompt_02_bcb_api.md)**
