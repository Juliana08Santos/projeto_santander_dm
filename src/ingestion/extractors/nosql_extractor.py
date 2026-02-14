"""
NoSQL Database Extractor
=========================

Extrai dados de bancos NoSQL:
- MongoDB
- Elasticsearch

Autor: Equipe Santander Data Engineering
"""

import pandas as pd
from typing import Dict, Any, Optional, List
import json

from . import BaseExtractor, ExtractionError, SourceType, ExtractorFactory


class NoSQLExtractor(BaseExtractor):
    """
    Extrator de bancos NoSQL.
    
    Config:
        database_type (str): "mongodb" ou "elasticsearch"
        host (str): Host do banco
        port (int): Porta
        database (str): Nome do database (MongoDB) ou index (ES)
        collection (str): Nome da collection (MongoDB only)
        
        # Authentication
        username (str): Usuário (opcional)
        password (str): Senha (opcional)
        
        # Query
        query (dict): Query/filter (MongoDB: find filter, ES: query DSL)
        limit (int): Limite de documentos (default: sem limite)
        
    Example MongoDB:
        >>> config = {
        ...     "database_type": "mongodb",
        ...     "host": "localhost",
        ...     "port": 27017,
        ...     "database": "stocks",
        ...     "collection": "prices",
        ...     "query": {"ticker": "PETR4.SA"}
        ... }
        >>> extractor = NoSQLExtractor(config)
        >>> df = extractor.extract()
    
    Example Elasticsearch:
        >>> config = {
        ...     "database_type": "elasticsearch",
        ...     "host": "localhost",
        ...     "port": 9200,
        ...     "database": "stocks-2026",
        ...     "query": {"match": {"ticker": "PETR4"}}
        ... }
        >>> extractor = NoSQLExtractor(config)
        >>> df = extractor.extract()
    """
    
    def validate_config(self) -> None:
        """Valida configuração"""
        required = ["database_type", "host", "database"]
        for field in required:
            if field not in self.config:
                raise ValueError(f"Config '{field}' é obrigatório")
        
        db_type = self.config["database_type"]
        if db_type not in ["mongodb", "elasticsearch"]:
            raise ValueError(
                f"database_type '{db_type}' inválido. "
                "Opções: 'mongodb', 'elasticsearch'"
            )
        
        if db_type == "mongodb" and "collection" not in self.config:
            raise ValueError("Config 'collection' obrigatório para MongoDB")
    
    def extract(self) -> pd.DataFrame:
        """
        Extrai dados do NoSQL.
        
        Returns:
            DataFrame com dados extraídos
            
        Raises:
            ExtractionError: Em caso de falha
        """
        db_type = self.config["database_type"]
        
        try:
            if db_type == "mongodb":
                return self._extract_mongodb()
            elif db_type == "elasticsearch":
                return self._extract_elasticsearch()
        
        except Exception as e:
            raise ExtractionError(f"Falha ao extrair de {db_type}: {str(e)}")
    
    def _extract_mongodb(self) -> pd.DataFrame:
        """Extrai de MongoDB"""
        try:
            from pymongo import MongoClient
        except ImportError:
            raise ExtractionError(
                "pymongo não instalado. Execute: pip install pymongo"
            )
        
        host = self.config["host"]
        port = self.config.get("port", 27017)
        database = self.config["database"]
        collection = self.config["collection"]
        
        # Connection string
        username = self.config.get("username")
        password = self.config.get("password")
        
        if username and password:
            conn_str = f"mongodb://{username}:{password}@{host}:{port}"
        else:
            conn_str = f"mongodb://{host}:{port}"
        
        # Connect
        client = MongoClient(conn_str)
        db = client[database]
        coll = db[collection]
        
        # Query
        query = self.config.get("query", {})
        limit = self.config.get("limit", 0)
        
        cursor = coll.find(query)
        
        if limit > 0:
            cursor = cursor.limit(limit)
        
        # Convert to DataFrame
        documents = list(cursor)
        
        client.close()
        
        if not documents:
            return pd.DataFrame()
        
        df = pd.DataFrame(documents)
        
        # Converter _id ObjectId para string
        if "_id" in df.columns:
            df["_id"] = df["_id"].astype(str)
        
        return df
    
    def _extract_elasticsearch(self) -> pd.DataFrame:
        """Extrai de Elasticsearch"""
        try:
            from elasticsearch import Elasticsearch
        except ImportError:
            raise ExtractionError(
                "elasticsearch não instalado. Execute: pip install elasticsearch"
            )
        
        host = self.config["host"]
        port = self.config.get("port", 9200)
        index = self.config["database"]
        
        # Connection
        username = self.config.get("username")
        password = self.config.get("password")
        
        if username and password:
            es = Elasticsearch(
                [f"http://{host}:{port}"],
                basic_auth=(username, password)
            )
        else:
            es = Elasticsearch([f"http://{host}:{port}"])
        
        # Query
        query = self.config.get("query", {"match_all": {}})
        limit = self.config.get("limit", 10000)
        
        # Search
        response = es.search(
            index=index,
            query=query,
            size=limit
        )
        
        es.close()
        
        # Extract hits
        hits = response["hits"]["hits"]
        
        if not hits:
            return pd.DataFrame()
        
        # Convert to DataFrame
        documents = [hit["_source"] for hit in hits]
        df = pd.DataFrame(documents)
        
        return df
    
    def get_metadata(self) -> Dict[str, Any]:
        """Retorna metadados"""
        metadata = super().get_metadata()
        
        metadata.update({
            "source_type": "NoSQL",
            "database_type": self.config["database_type"],
            "host": self.config["host"],
            "database": self.config["database"]
        })
        
        if self.config["database_type"] == "mongodb":
            metadata["collection"] = self.config["collection"]
        
        return metadata


# Register na factory
ExtractorFactory.register(SourceType.NOSQL, NoSQLExtractor)
