"""
Lambda Architecture - Serving Layer
Merge de dados do Batch Layer + Speed Layer

Características:
- Query router inteligente
- Dados antigos: Batch Layer (PostgreSQL)
- Dados recentes: Speed Layer (Redis) 
- Cache strategy para performance
- API REST para consultas
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union
import pandas as pd
from dataclasses import dataclass

from src.orchestration.batch_layer import BatchLayer
from src.orchestration.speed_layer import SpeedLayer
from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class QueryResult:
    """Resultado de uma query do serving layer"""
    data: Union[Dict, List[Dict], pd.DataFrame]
    source: str  # 'batch', 'speed', 'merged'
    cache_hit: bool
    latency_ms: float
    timestamp: datetime
    
    def to_dict(self) -> Dict:
        """Converter para dicionário"""
        return {
            'data': self.data if isinstance(self.data, (dict, list)) else self.data.to_dict('records'),
            'source': self.source,
            'cache_hit': self.cache_hit,
            'latency_ms': self.latency_ms,
            'timestamp': self.timestamp.isoformat()
        }


class ServingLayer:
    """
    Serving Layer da Arquitetura Lambda
    Merge e disponibilização de dados das camadas Batch e Speed
    """
    
    def __init__(
        self,
        batch_layer: Optional[BatchLayer] = None,
        speed_layer: Optional[SpeedLayer] = None,
        cache_ttl: int = 300  # 5 minutos
    ):
        """
        Inicializar Serving Layer
        
        Argumentos:
            batch_layer: Instância do Batch Layer
            speed_layer: Instância do Speed Layer
            cache_ttl: TTL do cache em segundos
        """
        self.batch_layer = batch_layer or BatchLayer()
        self.speed_layer = speed_layer or SpeedLayer()
        self.cache_ttl = cache_ttl
        
        # Simple in-memory cache
        self.cache: Dict[str, QueryResult] = {}
    
    def _get_cache_key(self, query_type: str, **kwargs) -> str:
        """Gerar chave de cache"""
        key_parts = [query_type] + [f"{k}={v}" for k, v in sorted(kwargs.items())]
        return ":".join(key_parts)
    
    def _check_cache(self, cache_key: str) -> Optional[QueryResult]:
        """Verificar cache"""
        if cache_key in self.cache:
            result = self.cache[cache_key]
            age = (datetime.now() - result.timestamp).total_seconds()
            
            if age < self.cache_ttl:
                logger.debug(f"Cache hit: {cache_key}")
                return result
            else:
                # Expired
                del self.cache[cache_key]
        
        return None
    
    def _save_cache(self, cache_key: str, result: QueryResult) -> None:
        """Salvar no cache"""
        self.cache[cache_key] = result
        logger.debug(f"Cache saved: {cache_key}")
    
    def get_ticker_data(
        self, 
        ticker: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        include_realtime: bool = True
    ) -> QueryResult:
        """
        Obter dados de um ticker com merge inteligente
        
        Args:
            ticker: Código do ativo
            start_date: Data inicial (opcional)
            end_date: Data final (opcional)
            include_realtime: Incluir dados do speed layer
        
        Returns:
            QueryResult com dados merged
        """
        start_time = datetime.now()
        
        # Check cache
        cache_key = self._get_cache_key(
            'ticker_data',
            ticker=ticker,
            start_date=start_date,
            end_date=end_date,
            include_realtime=include_realtime
        )
        
        cached = self._check_cache(cache_key)
        if cached:
            return cached
        
        # Determine query strategy
        cutoff_date = datetime.now() - timedelta(days=1)
        
        historical_data = None
        realtime_data = None
        
        # 1. Historical data from Batch Layer
        if not start_date or start_date < cutoff_date:
            logger.info(f"Fetching historical data for {ticker} from Batch Layer")
            historical_data = self.batch_layer.get_aggregates(
                ticker=ticker,
                start_date=start_date,
                end_date=min(end_date or datetime.now(), cutoff_date)
            )
        
        # 2. Real-time data from Speed Layer
        if include_realtime:
            logger.info(f"Fetching real-time data for {ticker} from Speed Layer")
            realtime_data = self.speed_layer.get_current_metrics(ticker)
        
        # 3. Merge data
        merged_data = self._merge_data(historical_data, realtime_data, ticker)
        
        # Calculate latency
        latency_ms = (datetime.now() - start_time).total_seconds() * 1000
        
        # Determine source
        if historical_data is not None and realtime_data:
            source = 'merged'
        elif historical_data is not None:
            source = 'batch'
        elif realtime_data:
            source = 'speed'
        else:
            source = 'none'
        
        result = QueryResult(
            data=merged_data,
            source=source,
            cache_hit=False,
            latency_ms=latency_ms,
            timestamp=datetime.now()
        )
        
        # Save to cache
        self._save_cache(cache_key, result)
        
        logger.info(f"Query completed", extra={
            'ticker': ticker,
            'source': source,
            'latency_ms': latency_ms
        })
        
        return result
    
    def _merge_data(
        self,
        historical: Optional[pd.DataFrame],
        realtime: Optional[Dict],
        ticker: str
    ) -> Dict:
        """
        Merge dados históricos e em tempo real
        
        Args:
            historical: DataFrame do batch layer
            realtime: Dict do speed layer
            ticker: Código do ativo
        
        Returns:
            Dados merged
        """
        merged = {
            'ticker': ticker,
            'historical': None,
            'realtime': None
        }
        
        # Historical data
        if historical is not None and not historical.empty:
            merged['historical'] = {
                'records': len(historical),
                'first_date': historical['date'].min().isoformat() if 'date' in historical.columns else None,
                'last_date': historical['date'].max().isoformat() if 'date' in historical.columns else None,
                'summary': historical.describe().to_dict() if len(historical) > 0 else {}
            }
        
        # Real-time data
        if realtime:
            merged['realtime'] = realtime
        
        return merged
    
    def get_comparison(self, tickers: List[str]) -> QueryResult:
        """
        Comparar múltiplos tickers
        
        Args:
            tickers: Lista de tickers
        
        Returns:
            QueryResult com comparação
        """
        start_time = datetime.now()
        
        # Check cache
        cache_key = self._get_cache_key('comparison', tickers=','.join(sorted(tickers)))
        cached = self._check_cache(cache_key)
        if cached:
            return cached
        
        comparison = {}
        
        for ticker in tickers:
            # Get real-time metrics
            metrics = self.speed_layer.get_current_metrics(ticker)
            comparison[ticker] = metrics
        
        latency_ms = (datetime.now() - start_time).total_seconds() * 1000
        
        result = QueryResult(
            data=comparison,
            source='speed',
            cache_hit=False,
            latency_ms=latency_ms,
            timestamp=datetime.now()
        )
        
        self._save_cache(cache_key, result)
        
        return result
    
    def get_aggregated_metrics(
        self,
        ticker: str,
        metric_type: str = 'daily'
    ) -> QueryResult:
        """
        Obter métricas agregadas
        
        Args:
            ticker: Código do ativo
            metric_type: Tipo de agregação ('daily', 'weekly', 'monthly')
        
        Returns:
            QueryResult com métricas
        """
        start_time = datetime.now()
        
        # Check cache
        cache_key = self._get_cache_key('aggregated', ticker=ticker, metric_type=metric_type)
        cached = self._check_cache(cache_key)
        if cached:
            return cached
        
        # Get from batch layer (pre-computed aggregations)
        if metric_type == 'daily':
            # Last 30 days
            start_date = datetime.now() - timedelta(days=30)
            data = self.batch_layer.get_aggregates(
                ticker=ticker,
                start_date=start_date
            )
        else:
            # For weekly/monthly, compute from daily aggregates
            start_date = datetime.now() - timedelta(days=90)
            data = self.batch_layer.get_aggregates(
                ticker=ticker,
                start_date=start_date
            )
            
            if not data.empty and 'date' in data.columns:
                data['date'] = pd.to_datetime(data['date'])
                
                if metric_type == 'weekly':
                    data = data.resample('W', on='date').mean()
                elif metric_type == 'monthly':
                    data = data.resample('M', on='date').mean()
        
        latency_ms = (datetime.now() - start_time).total_seconds() * 1000
        
        result = QueryResult(
            data=data.to_dict('records') if not data.empty else [],
            source='batch',
            cache_hit=False,
            latency_ms=latency_ms,
            timestamp=datetime.now()
        )
        
        self._save_cache(cache_key, result)
        
        return result
    
    def get_health_status(self) -> Dict:
        """
        Verificar status de saúde das camadas
        
        Returns:
            Status de saúde
        """
        status = {
            'timestamp': datetime.now().isoformat(),
            'batch_layer': 'unknown',
            'speed_layer': 'unknown',
            'cache_size': len(self.cache)
        }
        
        # Check Batch Layer
        try:
            # Test query
            result = self.batch_layer.get_aggregates(start_date=datetime.now() - timedelta(days=1))
            status['batch_layer'] = 'healthy' if not result.empty else 'no_data'
        except Exception as e:
            status['batch_layer'] = f'error: {str(e)}'
        
        # Check Speed Layer
        try:
            latency = self.speed_layer.get_realtime_latency()
            status['speed_layer'] = latency['status']
            status['speed_layer_latency_ms'] = latency.get('latency_ms')
        except Exception as e:
            status['speed_layer'] = f'error: {str(e)}'
        
        return status
    
    def clear_cache(self) -> None:
        """Limpar cache"""
        self.cache = {}
        logger.info("Cache cleared")


# CLI Interface
if __name__ == "__main__":
    import argparse
    import json
    
    parser = argparse.ArgumentParser(description='Serving Layer Queries')
    parser.add_argument('--ticker', type=str, help='Ticker symbol')
    parser.add_argument('--compare', nargs='+', help='Compare multiple tickers')
    parser.add_argument('--aggregation', choices=['daily', 'weekly', 'monthly'], help='Aggregation type')
    parser.add_argument('--health', action='store_true', help='Check health status')
    
    args = parser.parse_args()
    
    serving = ServingLayer()
    
    if args.health:
        status = serving.get_health_status()
        print("Health Status:")
        print(json.dumps(status, indent=2))
    
    elif args.compare:
        result = serving.get_comparison(args.compare)
        print("Comparison:")
        print(json.dumps(result.to_dict(), indent=2))
    
    elif args.ticker:
        if args.aggregation:
            result = serving.get_aggregated_metrics(args.ticker, args.aggregation)
        else:
            result = serving.get_ticker_data(args.ticker)
        
        print(f"Data for {args.ticker}:")
        print(json.dumps(result.to_dict(), indent=2))
    
    else:
        parser.print_help()
