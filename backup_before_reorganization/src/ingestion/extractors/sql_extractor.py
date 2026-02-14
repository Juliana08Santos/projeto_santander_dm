"""
SQL Database Extractor
======================

Extrai dados de bancos SQL com suporte a:
- PostgreSQL
- MySQL
- SQL Server
- Change Data Capture (CDC)
- Incremental extraction

Autor: Equipe Santander Data Engineering
"""

import pandas as pd
from typing import Dict, Any, Optional
from sqlalchemy import create_engine, text
from datetime import datetime

from . import BaseExtractor, ExtractionError, SourceType, ExtractorFactory


class SQLExtractor(BaseExtractor):
    """
    Extrator de bancos SQL.
    
    Config:
        connection_string (str): SQLAlchemy connection string
            - PostgreSQL: "postgresql://user:pass@host:5432/db"
            - MySQL: "mysql://user:pass@host:3306/db"
            - SQL Server: "mssql+pyodbc://user:pass@host/db"
        
        query (str): SQL query para executar
        table (str): Nome da tabela (alternativa a query)
        
        # Incremental extraction
        incremental (bool): Habilita extração incremental
        timestamp_column (str): Coluna de timestamp para CDC
        last_extracted_value: Último valor extraído (para checkpoint)
        
        # Performance
        chunksize (int): Tamanho do chunk para leitura (default: 10000)
        
    Example:
        >>> config = {
        ...     "connection_string": "postgresql://user:pass@localhost/db",
        ...     "query": "SELECT * FROM stock_prices WHERE date > %(start_date)s",
        ...     "params": {"start_date": "2026-01-01"}
        ... }
        >>> extractor = SQLExtractor(config)
        >>> df = extractor.extract()
    """
    
    def validate_config(self) -> None:
        """Valida configuração"""
        if "connection_string" not in self.config:
            raise ValueError("Config 'connection_string' é obrigatório")
        
        if "query" not in self.config and "table" not in self.config:
            raise ValueError("Config 'query' ou 'table' é obrigatório")
        
        if "incremental" in self.config and self.config["incremental"]:
            if "timestamp_column" not in self.config:
                raise ValueError(
                    "Config 'timestamp_column' obrigatório para extração incremental"
                )
    
    def extract(self) -> pd.DataFrame:
        """
        Extrai dados do banco SQL.
        
        Returns:
            DataFrame com dados extraídos
            
        Raises:
            ExtractionError: Em caso de falha
        """
        try:
            engine = create_engine(self.config["connection_string"])
            
            if self.config.get("incremental", False):
                df = self._extract_incremental(engine)
            else:
                df = self._extract_full(engine)
            
            engine.dispose()
            return df
        
        except Exception as e:
            raise ExtractionError(f"Falha ao extrair de SQL: {str(e)}")
    
    def _extract_full(self, engine) -> pd.DataFrame:
        """Extração completa (full reload)"""
        query = self._build_query()
        params = self.config.get("params", {})
        chunksize = self.config.get("chunksize", 10000)
        
        # Read em chunks para performance
        chunks = []
        for chunk in pd.read_sql(
            text(query),
            engine,
            params=params,
            chunksize=chunksize
        ):
            chunks.append(chunk)
        
        if not chunks:
            # Query sem resultados
            return pd.DataFrame()
        
        return pd.concat(chunks, ignore_index=True)
    
    def _extract_incremental(self, engine) -> pd.DataFrame:
        """
        Extração incremental (CDC - Change Data Capture).
        
        Usa timestamp_column para extrair apenas registros novos/modificados.
        """
        timestamp_column = self.config["timestamp_column"]
        last_value = self.config.get("last_extracted_value", None)
        
        query = self._build_query()
        
        # Adicionar filtro WHERE para incremental
        if last_value:
            if "WHERE" in query.upper():
                query += f" AND {timestamp_column} > :last_value"
            else:
                query += f" WHERE {timestamp_column} > :last_value"
        
        # Ordenar por timestamp para checkpoint
        query += f" ORDER BY {timestamp_column}"
        
        params = self.config.get("params", {})
        if last_value:
            params["last_value"] = last_value
        
        df = pd.read_sql(text(query), engine, params=params)
        
        # Salvar último valor para próxima extração
        if not df.empty:
            self.last_extracted_timestamp = df[timestamp_column].max()
        
        return df
    
    def _build_query(self) -> str:
        """Constrói query SQL"""
        if "query" in self.config:
            return self.config["query"]
        
        # Query a partir de table name
        table = self.config["table"]
        columns = self.config.get("columns", "*")
        
        if isinstance(columns, list):
            columns = ", ".join(columns)
        
        return f"SELECT {columns} FROM {table}"
    
    def get_metadata(self) -> Dict[str, Any]:
        """Retorna metadados"""
        metadata = super().get_metadata()
        
        # Mascarar senha na connection string
        conn_str = self.config["connection_string"]
        if "@" in conn_str:
            parts = conn_str.split("@")
            masked = parts[0].split("://")[0] + "://***@" + parts[1]
        else:
            masked = conn_str
        
        metadata.update({
            "source_type": "SQL",
            "connection": masked,
            "incremental": self.config.get("incremental", False)
        })
        
        if hasattr(self, "last_extracted_timestamp"):
            metadata["last_timestamp"] = str(self.last_extracted_timestamp)
        
        return metadata
    
    def get_checkpoint(self) -> Any:
        """
        Retorna checkpoint para persistência.
        
        Returns:
            Último timestamp extraído (para retomar extração)
        """
        return getattr(self, "last_extracted_timestamp", None)


# Register na factory
ExtractorFactory.register(SourceType.SQL, SQLExtractor)
