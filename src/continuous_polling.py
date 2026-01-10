"""
ContinuousPolling - Implementa polling contínuo para ingestão em tempo real.
Com detecção de mudanças via hash e salvamento incremental.
"""

import threading
import hashlib
import random
import time
import logging
from typing import List
from pathlib import Path
from datetime import datetime
import pandas as pd

logger = logging.getLogger(__name__)


class ContinuousPolling:
    """
    Implementa polling contínuo para ingestão em tempo real.
    Simula variações de preços para demonstração (API HG Brasil requer key).
    """
    
    def __init__(self, tickers: List[str], interval: int = 5, bronze_path: str = "data/bronze"):
        """
        Args:
            tickers: Lista de tickers para monitorar
            interval: Intervalo entre consultas em segundos
            bronze_path: Caminho para Bronze Layer
        """
        self.tickers = tickers
        self.interval = interval
        self.bronze_path = bronze_path
        self.active = False
        self.last_state = {}
        self.polling_stats = {
            'requests': 0,
            'changes_detected': 0,
            'records_saved': 0,
            'start_time': None,
            'last_update': None,
            'errors': 0
        }
        
        # Preços base simulados (valores realistas jan/2026)
        self.base_prices = {
            'PETR4': 38.50, 'VALE3': 60.20, 'ITUB4': 25.80, 'BBDC4': 14.90,
            'ABEV3': 12.30, 'WEGE3': 45.60, 'RENT3': 62.40, 'BBAS3': 28.70,
            'MGLU3': 3.25, 'LREN3': 16.80
        }
        
        logger.info(f" Polling configurado: {len(tickers)} tickers, intervalo {interval}s")
    
    def calculate_hash(self, data: dict) -> str:
        """
        Calcula hash dos dados para detectar mudanças.
        
        Args:
            data: Dicionário com dados da cotação
            
        Returns:
            Hash MD5 dos dados
        """
        data_str = f"{data.get('price', 0)}-{data.get('volume', 0)}-{data.get('change_percent', 0)}"
        return hashlib.md5(data_str.encode()).hexdigest()
    
    def simulate_market_data(self) -> pd.DataFrame:
        """
        Simula dados de mercado com variações realistas.
        Em produção, seria substituído por chamadas à API real.
        
        Returns:
            DataFrame com cotações simuladas
        """
        records = []
        
        for ticker in self.tickers:
            base_price = self.base_prices.get(ticker, 10.0)
            
            # Variação aleatória de -2% a +2%
            variation = random.uniform(-0.02, 0.02)
            price = base_price * (1 + variation)
            change_percent = variation * 100
            
            # Volume aleatório
            volume = random.randint(1_000_000, 50_000_000)
            
            records.append({
                'symbol': ticker,
                'shortName': f'{ticker}.SA',
                'regularMarketPrice': round(price, 2),
                'regularMarketChange': round(base_price * variation, 2),
                'regularMarketChangePercent': round(change_percent, 2),
                'regularMarketVolume': volume,
                'marketCap': int(price * volume * 100),
                'extracted_at': datetime.now()
            })
        
        return pd.DataFrame(records)
    
    def poll_once(self) -> int:
        """
        Executa uma consulta e processa os dados.
        
        Returns:
            Número de mudanças detectadas
        """
        changes = 0
        
        try:
            self.polling_stats['requests'] += 1
            
            # Simular dados (em produção usaria API real)
            df_quotes = self.simulate_market_data()
            
            if df_quotes.empty:
                logger.warning("Polling: Nenhum dado recebido")
                return 0
            
            # Detectar mudanças via hash
            new_records = []
            for _, row in df_quotes.iterrows():
                ticker = row['symbol']
                current_hash = self.calculate_hash({
                    'price': row['regularMarketPrice'],
                    'volume': row['regularMarketVolume'],
                    'change_percent': row['regularMarketChangePercent']
                })
                
                # Se mudou ou é primeiro registro
                if ticker not in self.last_state or self.last_state[ticker] != current_hash:
                    self.last_state[ticker] = current_hash
                    new_records.append(row)
                    changes += 1
            
            # Salvar apenas registros que mudaram
            if new_records:
                df_changes = pd.DataFrame(new_records)
                
                # Salvar incrementalmente
                output_path = Path(self.bronze_path) / "polling_quotes"
                output_path.mkdir(parents=True, exist_ok=True)
                
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = output_path / f"polling_quotes_{timestamp}.parquet"
                
                df_changes.to_parquet(
                    filename,
                    engine='pyarrow',
                    compression='snappy',
                    index=False
                )
                
                self.polling_stats['changes_detected'] += changes
                self.polling_stats['records_saved'] += len(df_changes)
                self.polling_stats['last_update'] = datetime.now()
                
                logger.info(f" Polling: {changes} mudanças detectadas, {len(df_changes)} registros salvos")
            
            return changes
            
        except Exception as e:
            self.polling_stats['errors'] += 1
            logger.error(f"Polling erro: {e}")
            return 0
    
    def run(self):
        """
        Loop principal do polling contínuo.
        Roda em thread separada.
        """
        self.polling_stats['start_time'] = datetime.now()
        logger.info(" Polling thread iniciada")
        
        request_count = 0
        
        while self.active:
            changes = self.poll_once()
            request_count += 1
            
            # Exibir métricas a cada 25 segundos (5 requests)
            if request_count % 5 == 0:
                elapsed = (datetime.now() - self.polling_stats['start_time']).total_seconds()
                rate = self.polling_stats['requests'] / elapsed * 60 if elapsed > 0 else 0
                
                logger.info("="*60)
                logger.info(f" POLLING METRICS - {request_count} requests")
                logger.info(f"   ⏱️  Uptime: {int(elapsed)}s")
                logger.info(f"    Mudanças: {self.polling_stats['changes_detected']}")
                logger.info(f"    Registros: {self.polling_stats['records_saved']}")
                logger.info(f"    Rate: {rate:.1f} req/min")
                logger.info(f"    Erros: {self.polling_stats['errors']}")
                logger.info("="*60)
            
            # Aguardar intervalo
            time.sleep(self.interval)
        
        logger.info("🛑 Polling thread finalizada")
    
    def start(self):
        """Inicia o polling em thread separada."""
        self.active = True
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()
        logger.info(" Polling iniciado em thread separada")
    
    def stop(self):
        """Para o polling gracefully."""
        self.active = False
        if hasattr(self, 'thread'):
            self.thread.join(timeout=10)
        logger.info(" Polling parado com sucesso")
    
    def get_stats(self) -> dict:
        """Retorna estatísticas atuais do polling."""
        if self.polling_stats['start_time']:
            elapsed = (datetime.now() - self.polling_stats['start_time']).total_seconds()
            return {
                **self.polling_stats,
                'elapsed_seconds': elapsed,
                'is_active': self.active
            }
        return {'is_active': False}

# Polling implementado
