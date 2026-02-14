"""
CSV Data Extractor
==================

Extrai dados de arquivos CSV de múltiplas fontes:
- Local filesystem
- S3/MinIO buckets
- HTTP URLs

Autor: Equipe Santander Data Engineering
"""

import pandas as pd
import requests
from pathlib import Path
from typing import Dict, Any, Optional
import boto3
from io import StringIO

from . import BaseExtractor, ExtractionError, SourceType, ExtractorFactory


class CSVExtractor(BaseExtractor):
    """
    Extrator de arquivos CSV.
    
    Config:
        path (str): Caminho do arquivo
            - Local: "/path/to/file.csv"
            - S3: "s3://bucket/path/file.csv"
            - HTTP: "https://example.com/data.csv"
        encoding (str): Encoding do arquivo (default: utf-8)
        delimiter (str): Delimitador (default: ,)
        skip_rows (int): Linhas para pular (default: 0)
        columns (list): Colunas específicas para ler (default: todas)
    
    Example:
        >>> config = {
        ...     "path": "s3://my-bucket/data.csv",
        ...     "encoding": "utf-8",
        ...     "delimiter": ","
        ... }
        >>> extractor = CSVExtractor(config)
        >>> df = extractor.extract()
    """
    
    def validate_config(self) -> None:
        """Valida configuração do CSV extractor"""
        if "path" not in self.config:
            raise ValueError("Config 'path' é obrigatório")
        
        path = self.config["path"]
        if not isinstance(path, str):
            raise ValueError("Config 'path' deve ser string")
        
        # Validar formato do path
        if not any([
            path.startswith("s3://"),
            path.startswith("http://"),
            path.startswith("https://"),
            Path(path).exists() or True  # Local path (pode não existir ainda)
        ]):
            raise ValueError(
                f"Path inválido: {path}. "
                "Deve ser local path, s3://, http:// ou https://"
            )
    
    def extract(self) -> pd.DataFrame:
        """
        Extrai dados do CSV.
        
        Returns:
            DataFrame com dados extraídos
            
        Raises:
            ExtractionError: Em caso de falha
        """
        path = self.config["path"]
        encoding = self.config.get("encoding", "utf-8")
        delimiter = self.config.get("delimiter", ",")
        skip_rows = self.config.get("skip_rows", 0)
        columns = self.config.get("columns", None)
        
        try:
            if path.startswith("s3://"):
                df = self._extract_from_s3(path, encoding, delimiter, skip_rows, columns)
            elif path.startswith("http://") or path.startswith("https://"):
                df = self._extract_from_http(path, encoding, delimiter, skip_rows, columns)
            else:
                df = self._extract_from_local(path, encoding, delimiter, skip_rows, columns)
            
            return df
        
        except Exception as e:
            raise ExtractionError(f"Falha ao extrair CSV '{path}': {str(e)}")
    
    def _extract_from_local(
        self,
        path: str,
        encoding: str,
        delimiter: str,
        skip_rows: int,
        columns: Optional[list]
    ) -> pd.DataFrame:
        """Extrai de arquivo local"""
        return pd.read_csv(
            path,
            encoding=encoding,
            delimiter=delimiter,
            skiprows=skip_rows,
            usecols=columns
        )
    
    def _extract_from_s3(
        self,
        s3_path: str,
        encoding: str,
        delimiter: str,
        skip_rows: int,
        columns: Optional[list]
    ) -> pd.DataFrame:
        """
        Extrai de S3/MinIO.
        
        S3 path format: s3://bucket/path/to/file.csv
        """
        # Parse S3 path
        path_parts = s3_path.replace("s3://", "").split("/", 1)
        bucket = path_parts[0]
        key = path_parts[1] if len(path_parts) > 1 else ""
        
        # S3/MinIO config
        s3_endpoint = self.config.get("s3_endpoint", None)
        aws_access_key = self.config.get("aws_access_key", None)
        aws_secret_key = self.config.get("aws_secret_key", None)
        
        # Create S3 client
        s3_client = boto3.client(
            's3',
            endpoint_url=s3_endpoint,
            aws_access_key_id=aws_access_key,
            aws_secret_access_key=aws_secret_key
        )
        
        # Download file
        response = s3_client.get_object(Bucket=bucket, Key=key)
        csv_content = response['Body'].read().decode(encoding)
        
        # Parse CSV
        return pd.read_csv(
            StringIO(csv_content),
            delimiter=delimiter,
            skiprows=skip_rows,
            usecols=columns
        )
    
    def _extract_from_http(
        self,
        url: str,
        encoding: str,
        delimiter: str,
        skip_rows: int,
        columns: Optional[list]
    ) -> pd.DataFrame:
        """Extrai de URL HTTP/HTTPS"""
        timeout = self.config.get("timeout", 30)
        
        response = requests.get(url, timeout=timeout)
        response.raise_for_status()
        
        csv_content = response.content.decode(encoding)
        
        return pd.read_csv(
            StringIO(csv_content),
            delimiter=delimiter,
            skiprows=skip_rows,
            usecols=columns
        )
    
    def get_metadata(self) -> Dict[str, Any]:
        """Retorna metadados da extração"""
        metadata = super().get_metadata()
        metadata.update({
            "source_type": "CSV",
            "path": self.config["path"],
            "encoding": self.config.get("encoding", "utf-8"),
            "delimiter": self.config.get("delimiter", ",")
        })
        return metadata


def export_postgres_to_csv(
    table: str,
    output_path: str,
    db_config: Dict[str, Any] = None
) -> str:
    """
    Helper function: Exporta tabela PostgreSQL para CSV usando COPY command.
    
    COPY é muito mais rápido que SELECT (native PostgreSQL).
    
    Args:
        table: Nome da tabela (ex: 'silver.stock_prices')
        output_path: Caminho do CSV de saída
        db_config: Configurações de conexão (opcional)
        
    Returns:
        Path do arquivo criado
    """
    import psycopg2
    import os
    
    db_config = db_config or {
        'host': os.getenv('POSTGRES_HOST', 'localhost'),
        'port': os.getenv('POSTGRES_PORT', '5432'),
        'database': os.getenv('POSTGRES_DB', 'stocks_db'),
        'user': os.getenv('POSTGRES_USER', 'postgres'),
        'password': os.getenv('POSTGRES_PASSWORD', 'postgres123')
    }
    
    # Cria diretório se não existir
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    conn = psycopg2.connect(**db_config)
    cur = conn.cursor()
    
    # COPY command (native PostgreSQL, muito rápido)
    with open(output_path, 'w', encoding='utf-8') as f:
        cur.copy_expert(
            f"COPY (SELECT * FROM {table}) TO STDOUT WITH CSV HEADER",
            f
        )
    
    cur.close()
    conn.close()
    
    return output_path


# Register na factory
ExtractorFactory.register(SourceType.CSV, CSVExtractor)
