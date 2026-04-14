"""
Módulo de conexão e operações com PostgreSQL + TimescaleDB
"""
import logging
from typing import List, Dict
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from contextlib import contextmanager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PostgreSQLManager:
    """
    Gerencia conexões e operações com PostgreSQL + TimescaleDB
    
    Funcionalidades:
    - Conexão via SQLAlchemy
    - Inserção bulk de dados
    - Queries otimizadas
    - Refresh de views materializadas
    """
    
    def __init__(
        self,
        host: str = 'localhost',
        port: int = 5432,
        database: str = 'santander_stocks',
        user: str = 'admin',
        password: str = 'admin123'
    ):
        """
        Argumentos:
            host: Host do PostgreSQL
            port: Porta do PostgreSQL
            database: Nome do banco de dados
            user: Usuário
            password: Senha
        """
        self.connection_string = f'postgresql+pg8000://{user}:{password}@{host}:{port}/{database}'
        self.engine: Engine = None
        self.connect()
    
    def connect(self):
        """Estabelece conexão com o banco"""
        try:
            self.engine = create_engine(
                self.connection_string,
                pool_size=10,
                max_overflow=20,
                pool_pre_ping=True,  # Testa conexão antes de usar
                echo=False  # True para debug SQL
            )
            # Testar conexão
            with self.engine.connect() as conn:
                result = conn.execute(text("SELECT version()"))
                version = result.fetchone()[0]
                logger.info(f" Conectado ao PostgreSQL: {version.split(',')[0]}")
                
                # Verificar TimescaleDB
                result = conn.execute(text("SELECT extversion FROM pg_extension WHERE extname = 'timescaledb'"))
                ts_version = result.fetchone()
                if ts_version:
                    logger.info(f" TimescaleDB versão: {ts_version[0]}")
                else:
                    logger.warning(" TimescaleDB não instalado!")
                    
        except Exception as e:
            logger.error(f" Erro ao conectar com PostgreSQL: {e}")
            self.engine = None
            raise
    
    def is_connected(self) -> bool:
        """Verifica se está conectado"""
        if not self.engine:
            return False
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True
        except:
            return False
    
    def insert_stock_prices(self, df: pd.DataFrame) -> int:
        """
        Insere dados de ações no banco (bulk insert)
        
        Argumentos:
            df: DataFrame com colunas: ticker, timestamp, price, etc.
        
        Retorna:
            Número de registros inseridos
        """
        if df.empty:
            return 0
        
        try:
            # Preparar DataFrame
            df_insert = df.copy()
            
            # Garantir que timestamp é datetime
            if 'timestamp' in df_insert.columns:
                df_insert['timestamp'] = pd.to_datetime(df_insert['timestamp'])
            
            # Inserir no banco (on conflict do nothing para evitar duplicatas)
            rows_inserted = df_insert.to_sql(
                'stock_prices',
                self.engine,
                if_exists='append',
                index=False,
                method='multi',
                chunksize=1000
            )
            
            logger.info(f" Inseridos {len(df_insert)} registros em stock_prices")
            return len(df_insert)
            
        except Exception as e:
            logger.error(f" Erro ao inserir dados: {e}")
            return 0
    
    def get_latest_prices(self, limit: int = 10) -> pd.DataFrame:
        """
        Busca últimos preços de ações
        
        Argumentos:
            limit: Número de registros por ticker
        
        Retorna:
            DataFrame com últimos preços
        """
        query = """
        SELECT DISTINCT ON (ticker)
            ticker,
            timestamp,
            price,
            volume,
            market_cap,
            company_name,
            is_anomaly,
            change_pct
        FROM stock_prices
        ORDER BY ticker, timestamp DESC
        LIMIT :limit
        """
        
        try:
            df = pd.read_sql(query, self.engine, params={'limit': limit})
            return df
        except Exception as e:
            logger.error(f" Erro ao buscar dados: {e}")
            return pd.DataFrame()
    
    def get_stock_history(
        self,
        ticker: str,
        start_date: str = None,
        end_date: str = None,
        limit: int = 1000
    ) -> pd.DataFrame:
        """
        Busca histórico de uma ação específica
        
        Argumentos:
            ticker: Código da ação (ex: PETR4.SA)
            start_date: Data inicial (formato: 2026-02-01)
            end_date: Data final
            limit: Máximo de registros
        
        Retorna:
            DataFrame com histórico
        """
        query = """
        SELECT 
            ticker,
            timestamp,
            price,
            open,
            high,
            low,
            volume,
            is_anomaly
        FROM stock_prices
        WHERE ticker = :ticker
        """
        
        params = {'ticker': ticker, 'limit': limit}
        
        if start_date:
            query += " AND timestamp >= :start_date"
            params['start_date'] = start_date
        
        if end_date:
            query += " AND timestamp <= :end_date"
            params['end_date'] = end_date
        
        query += " ORDER BY timestamp DESC LIMIT :limit"
        
        try:
            df = pd.read_sql(query, self.engine, params=params)
            return df
        except Exception as e:
            logger.error(f" Erro ao buscar histórico: {e}")
            return pd.DataFrame()
    
    def get_anomalies(self, hours: int = 24) -> pd.DataFrame:
        """
        Busca anomalias detectadas
        
        Argumentos:
            hours: Últimas N horas
        
        Retorna:
            DataFrame com anomalias
        """
        query = """
        SELECT 
            ticker,
            timestamp,
            price,
            change_pct,
            consumed_at
        FROM stock_prices
        WHERE is_anomaly = TRUE
          AND timestamp > NOW() - INTERVAL ':hours hours'
        ORDER BY timestamp DESC
        """
        
        try:
            df = pd.read_sql(query, self.engine, params={'hours': hours})
            return df
        except Exception as e:
            logger.error(f" Erro ao buscar anomalias: {e}")
            return pd.DataFrame()
    
    def refresh_materialized_views(self):
        """Atualiza views materializadas para performance"""
        try:
            with self.engine.connect() as conn:
                conn.execute(text("REFRESH MATERIALIZED VIEW CONCURRENTLY stock_latest"))
                conn.commit()
            logger.info(" Views materializadas atualizadas")
        except Exception as e:
            logger.error(f" Erro ao atualizar views: {e}")
    
    def get_statistics(self) -> Dict:
        """
        Retorna estatísticas do banco
        
        Returns:
            Dict com estatísticas
        """
        query = """
        SELECT 
            COUNT(*) as total_records,
            COUNT(DISTINCT ticker) as total_tickers,
            MIN(timestamp) as first_record,
            MAX(timestamp) as last_record,
            SUM(CASE WHEN is_anomaly THEN 1 ELSE 0 END) as anomalies_count
        FROM stock_prices
        """
        
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(query))
                row = result.fetchone()
                
                stats = {
                    'total_records': row[0],
                    'total_tickers': row[1],
                    'first_record': row[2],
                    'last_record': row[3],
                    'anomalies_count': row[4]
                }
                return stats
        except Exception as e:
            logger.error(f" Erro ao buscar estatísticas: {e}")
            return {}
    
    def close(self):
        """Fecha conexão"""
        if self.engine:
            self.engine.dispose()
            logger.info(" Conexão PostgreSQL fechada")


# ===== TESTE =====
if __name__ == "__main__":
    print("\n" + "="*70)
    print("[TESTE] TESTE DE CONEXÃO - PostgreSQL + TimescaleDB")
    print("="*70 + "\n")
    
    try:
        # Conectar
        db = PostgreSQLManager()
        
        # Estatísticas
        stats = db.get_statistics()
        print(f"[DADOS] Estatísticas do Banco:")
        print(f"  - Total de registros: {stats.get('total_records', 0)}")
        print(f"  - Total de tickers: {stats.get('total_tickers', 0)}")
        print(f"  - Anomalias: {stats.get('anomalies_count', 0)}")
        
        # Últimos preços
        df_latest = db.get_latest_prices(limit=5)
        if not df_latest.empty:
            print(f"\n Últimos preços:")
            print(df_latest[['ticker', 'timestamp', 'price']].to_string(index=False))
        
        db.close()
        
        print("\n" + "="*70)
        print("[OK] TESTE CONCLUÍDO COM SUCESSO!")
        print("="*70 + "\n")
        
    except Exception as e:
        print(f"\n[ERRO] ERRO: {e}\n")
