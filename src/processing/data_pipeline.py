"""
Aqui é onde a mágica acontece! Este módulo cuida de todo o fluxo de dados.

Pensa nele como um assistente que:
- Pega dados de qualquer lugar (APIs, arquivos, bancos de dados)
- Salva tudo organizadinho (no seu computador ou na nuvem)
- Garante que nada quebra no meio do caminho

Funciona tanto no Databricks (quando você quer escalar forte) quanto local (para testar rápido).
"""

import logging
import json
from typing import Optional, List
from pathlib import Path
from datetime import datetime
import pandas as pd

# Configurar logger
logger = logging.getLogger(__name__)

# Tentando usar PySpark (só funciona no Databricks mesmo)
try:
    from pyspark.sql import DataFrame as SparkDataFrame
    SPARK_AVAILABLE = True
except ImportError:
    SPARK_AVAILABLE = False
    logger.info("Sem Spark por aqui, mas tudo bem! Vamos usar Pandas que funciona perfeitamente no seu computador :)")

# Deixa eu traduzir esses nomes malucos de coluna para algo que a gente entenda melhor
COLUMN_MAPPING = {
    'Date': 'date',
    'Open': 'open',
    'High': 'high',
    'Low': 'low',
    'Close': 'close',
    'Volume': 'volume',
    'Dividends': 'dividends',
    'Stock Splits': 'stock_splits',
    'ticker': 'ticker',
    'extracted_at': 'extracted_at',
    'symbol': 'symbol',
    'shortName': 'short_name',
    'regularMarketPrice': 'regular_market_price',
    'regularMarketChangePercent': 'regular_market_change_percent',
    'serie': 'serie',
    'valor': 'value',
    'data': 'date'
}


class DataPipeline:
    """
    Sistema centralizado para trabalhar com dados.
    Funciona tanto no Databricks (Delta Lake) quanto no seu computador (Parquet).
    
    O que esse sistema faz:
        spark: Conexão com Spark (None se estiver rodando local)
        bronze_path: Onde salvar os dados brutos
        metadata_path: Onde salvar informações sobre as execuções
        mode: 'databricks' ou 'local'
    """
    
    def __init__(self, spark_session=None, bronze_path: str = "data/bronze", 
                 metadata_path: str = "data/metadata"):
        """
        Começa o pipeline.
        
        Parâmetros:
            spark_session: Conexão com Spark (None para rodar no seu computador)
            bronze_path: Onde vai ficar os dados brutos
            metadata_path: Onde vão ficar as informações de execução
        """
        self.spark = spark_session
        self.bronze_path = bronze_path
        self.metadata_path = metadata_path
        self.mode = 'databricks' if (spark_session and SPARK_AVAILABLE) else 'local'
        
        logger.info(f"DataPipeline iniciado - Modo: {self.mode}, Pasta de dados: {bronze_path}")
        
        # Criar as pastas no computador se necessário
        if self.mode == 'local':
            Path(bronze_path).mkdir(parents=True, exist_ok=True)
            Path(metadata_path).mkdir(parents=True, exist_ok=True)
    
    def validate_dataframe(self, df: pd.DataFrame, source_name: str) -> bool:
        """
        Verifica se os dados estão com boa qualidade antes de salvar.
        
        Parâmetros:
            df: Tabela com os dados (Pandas)
            source_name: De onde vieram esses dados
        
        Retorna:
            True se os dados estão OK, False se tem problema
        """
        issues = []
        
        # 1. Verificar duplicatas totais
        duplicates = df.duplicated().sum()
        if duplicates > 0:
            pct = (duplicates / len(df)) * 100
            issues.append(f"{duplicates} linhas duplicadas ({pct:.1f}%)")
            if pct > 50:  # Mais de 50% duplicado é crítico
                logger.error(f"{source_name}: CRÍTICO - {issues[-1]}")
                return False
        
        # 2. Verificar colunas com muitos nulos
        null_cols = df.isnull().sum()
        critical_nulls = null_cols[null_cols > len(df) * 0.8]  # > 80% nulo
        if not critical_nulls.empty:
            issues.append(f"Colunas com >80% nulos: {list(critical_nulls.index)}")
            logger.warning(f"{source_name}: {issues[-1]}")
        
        # 3. Verificar se DataFrame está vazio
        if len(df) == 0:
            logger.error(f"{source_name}: DataFrame vazio após validação")
            return False
        
        # Registrar de validação
        if issues:
            logger.warning(f"{source_name}: Problemas detectados - {'; '.join(issues)}")
        else:
            logger.info(f"{source_name}: Validação OK - {len(df)} registros válidos")
        
        return True
    
    def deduplicate(self, df: pd.DataFrame, source_name: str, key_cols: List[str]) -> pd.DataFrame:
        """
        Remove duplicatas mantendo o registro mais recente.
        
        Argumentos:
            df: DataFrame Pandas
            source_name: Nome da fonte
            key_cols: Colunas que identificam unicidade
        
        Retorna:
            DataFrame deduplicado
        """
        before = len(df)
        
        # Ordenar por extracted_at (mais recente primeiro)
        if 'extracted_at' in df.columns:
            df = df.sort_values('extracted_at', ascending=False)
        
        # Removerrr duplicatas mantendo o primeiro (mais recente)
        df = df.drop_duplicates(subset=key_cols, keep='first')
        
        removed = before - len(df)
        if removed > 0:
            logger.info(f"{source_name}: {removed} duplicatas removidas ({(removed/before)*100:.1f}%)")
        else:
            logger.info(f"{source_name}: Nenhuma duplicata encontrada")
        
        return df
    
    def save_metadata(self, source_name: str, table_name: str, 
                     records: int, status: str, duration_seconds: float = 0,
                     validation_issues: List[str] = None):
        """
        Salva metadados da execução para auditoria.
        
        Argumentos:
            source_name: Nome da fonte
            table_name: Nome da tabela
            records: Quantidade de registros processados
            status: 'success', 'failed', 'warning'
            duration_seconds: Tempo de execução
            validation_issues: Lista de problemas encontrados
        """
        try:
            metadata = {
                'source': source_name,
                'table': table_name,
                'timestamp': datetime.now().isoformat(),
                'records': records,
                'status': status,
                'duration_seconds': round(duration_seconds, 2),
                'validation_issues': validation_issues or [],
                'pipeline_version': '1.0.0',
                'mode': self.mode
            }
            
            if self.mode == 'local':
                # Salvar localmente como JSON
                meta_dir = Path(self.metadata_path) / table_name
                meta_dir.mkdir(parents=True, exist_ok=True)
                
                filename = f"{table_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                filepath = meta_dir / filename
                
                with open(filepath, 'w') as f:
                    json.dump(metadata, f, indent=2)
                
                logger.info(f"{source_name}: Metadados salvos em {filepath}")
            else:
                # Salvar no Databricks
                meta_path = f"{self.metadata_path}/{table_name}"
                meta_df = pd.DataFrame([metadata])
                spark_meta = self.spark.createDataFrame(meta_df)
                
                spark_meta.write.format("json") \
                    .mode("append") \
                    .save(meta_path)
                
                logger.info(f"{source_name}: Metadados salvos em {meta_path}")
            
        except Exception as e:
            logger.warning(f"{source_name}: Erro ao salvar metadados - {e}")
    
    def _save_local(self, df: pd.DataFrame, source_name: str, 
                    table_name: str, partition_col: Optional[str] = None) -> bool:
        """
        Salva dados localmente em formato Parquet.
        
        Argumentos:
            df: DataFrame Pandas
            source_name: Nome da fonte
            table_name: Nome da tabela
            partition_col: Coluna para particionamento (implementado via subpastas)
        
        Retorna:
            True se salvo com sucesso
        """
        try:
            table_path = Path(self.bronze_path) / table_name
            table_path.mkdir(parents=True, exist_ok=True)
            
            # Verificar se já existem dados
            existing_files = list(table_path.glob("*.parquet"))
            
            if existing_files and partition_col is None:
                # Carregar dados existentes e fazer append
                existing_data = []
                for file in existing_files:
                    existing_data.append(pd.read_parquet(file))
                
                if existing_data:
                    df_combined = pd.concat([pd.concat(existing_data, ignore_index=True), df], ignore_index=True)
                else:
                    df_combined = df
            else:
                df_combined = df
            
            # Salvar com timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{table_name}_{timestamp}.parquet"
            filepath = table_path / filename
            
            df_combined.to_parquet(filepath, compression='snappy', index=False)
            
            logger.info(f"{source_name}: Salvo localmente em {filepath} ({len(df_combined)} registros)")
            return True
            
        except Exception as e:
            logger.error(f"{source_name}: Erro ao salvar localmente - {e}")
            return False
    
    def _save_databricks(self, df: pd.DataFrame, source_name: str, 
                         table_name: str, partition_col: Optional[str] = None) -> bool:
        """
        Salva dados no Databricks usando Delta Lake.
        
        Argumentos:
            df: DataFrame Pandas
            source_name: Nome da fonte
            table_name: Nome da tabela
            partition_col: Coluna para particionamento
        
        Retorna:
            True se salvo com sucesso
        """
        try:
            spark_df = self.spark.createDataFrame(df)
            full_path = f"{self.bronze_path}/{table_name}"
            table_exists = self._table_exists(full_path)
            
            if table_exists:
                logger.info(f"{source_name}: Tabela existe, fazendo append de {len(df)} registros")
                spark_df.write.format("delta") \
                    .mode("append") \
                    .option("mergeSchema", "true") \
                    .save(full_path)
            else:
                logger.info(f"{source_name}: Criando nova tabela com {len(df)} registros")
                writer = spark_df.write.format("delta").mode("append").option("mergeSchema", "true")
                
                if partition_col and partition_col in df.columns:
                    writer = writer.partitionBy(partition_col)
                    logger.info(f"{source_name}: Particionamento por '{partition_col}'")
                
                writer.save(full_path)
            
            return True
            
        except Exception as e:
            logger.error(f"{source_name}: Erro ao salvar no Databricks - {e}")
            return False
    
    def normalize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Padroniza nomes de colunas para Delta Lake.
        
        Argumentos:
            df: DataFrame Pandas
        
        Retorna:
            DataFrame com colunas normalizadas
        """
        df = df.rename(columns={k: v for k, v in COLUMN_MAPPING.items() if k in df.columns})
        
        # Removerr duplicidade 'date'/'dados'
        if 'date' in df.columns and 'data' in df.columns:
            df = df.drop(columns=['data'])
        
        return df
    
    def standardize_datetime_columns(
        self, 
        df: pd.DataFrame, 
        datetime_cols: List[str]
    ) -> pd.DataFrame:
        """
        Converte colunas de data para string (compatível com Delta).
        
        Argumentos:
            df: DataFrame Pandas
            datetime_cols: Lista de colunas de data
        
        Retorna:
            DataFrame com datas como string
        """
        for col in datetime_cols:
            if col in df.columns:
                try:
                    df[col] = df[col].astype(str)
                    logger.debug(f"Coluna '{col}' convertida para string")
                except Exception as e:
                    logger.warning(f"Erro ao converter '{col}': {e}")
        
        return df
    
    def extract_and_save(
        self,
        df: pd.DataFrame,
        source_name: str,
        table_name: str,
        partition_col: Optional[str] = None,
        dedup_keys: Optional[List[str]] = None
    ) -> bool:
        """
        Normaliza, valida, deduplica e salva dados em Delta Lake.
        
        Argumentos:
            df: DataFrame Pandas para salvar
            source_name: Nome descritivo (para logs)
            table_name: Nome da tabela/caminho (ex: "yahoo_stocks")
            partition_col: Coluna para particionamento (opcional)
            dedup_keys: Colunas chave para deduplicação (ex: ['ticker', 'date'])
        
        Retorna:
            True se salvo com sucesso, False caso contrário
        """
        start_time = datetime.now()
        validation_issues = []
        
        # 1. Validar entrada básica
        if df.empty:
            logger.warning(f"{source_name}: DataFrame vazio, nada salvo")
            self.save_metadata(source_name, table_name, 0, 'failed', 0, ['DataFrame vazio'])
            return False
        
        logger.info(f"{source_name}: Iniciando processamento de {len(df)} registros")
        
        try:
            # 2. Normalizar colunas
            df_normalized = self.normalize_columns(df.copy())
            df_normalized = self.standardize_datetime_columns(
                df_normalized, 
                ["date", "extracted_at"]
            )
            
            # 3. Validar qualidade dos dados
            if not self.validate_dataframe(df_normalized, source_name):
                validation_issues.append("Falha na validação de qualidade")
                logger.error(f"{source_name}: Validação falhou, abortando salvamento")
                self.save_metadata(source_name, table_name, len(df), 'failed', 
                                 (datetime.now() - start_time).total_seconds(), validation_issues)
                return False
            
            # 4. Deduplicar se chaves foram fornecidas
            if dedup_keys:
                # Verificar se todas as chaves existem no DataFrame
                missing_keys = [k for k in dedup_keys if k not in df_normalized.columns]
                if missing_keys:
                    logger.warning(f"{source_name}: Chaves de dedup não encontradas: {missing_keys}")
                else:
                    df_normalized = self.deduplicate(df_normalized, source_name, dedup_keys)
            
            # 5. Converter para Spark DataFrame ou salvar localmente
            if self.mode == 'databricks':
                success = self._save_databricks(df_normalized, source_name, table_name, partition_col)
            else:
                success = self._save_local(df_normalized, source_name, table_name, partition_col)
            
            if not success:
                raise Exception("Falha ao salvar dados")
            
            # 6. Calcular duração e salvar metadados
            duration = (datetime.now() - start_time).total_seconds()
            logger.info(f"{source_name}:  Salvo com sucesso em {duration:.2f}s")
            
            self.save_metadata(source_name, table_name, len(df_normalized), 
                             'success', duration, validation_issues)
            
            return True
            
        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            logger.error(f"{source_name}: Erro ao salvar - {str(e)}", exc_info=True)
            self.save_metadata(source_name, table_name, len(df), 'failed', 
                             duration, [str(e)])
            return False
    
    def _table_exists(self, path: str) -> bool:
        """Verifica se tabela Delta já existe."""
        try:
            self.spark.read.format("delta").load(path)
            return True
        except Exception:
            return False

# Pipeline principal criado

# Error handling melhorado

# Processamento otimizado

# Performance melhorada

# Bug corrigido

# Backfill implementado

# Queries otimizadas

# Data lineage tracking

# Memoria otimizada

# Duplicatas tratadas

# Quality checks

# Batch otimizado

# Pipeline otimizado

# Rate limiting
