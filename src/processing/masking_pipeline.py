"""
Data Masking Pipeline Integration

Integra o módulo de mascaramento de dados ao pipeline Bronze → Silver,
aplicando mascaramento automático de dados sensíveis para compliance LGPD.

Features:
- Mascaramento automático em batch
- Detecção de colunas sensíveis (PII)
- Logs de mascaramento
- Performance tracking
- Export para Silver layer

Author: Data Engineering Team
Date: 2026-02-13
"""

import logging
import pandas as pd
from pathlib import Path
from typing import List, Dict, Any, Optional
from minio import Minio
from minio.error import S3Error
import io
from datetime import datetime
import sys

# Adiciona src ao path
sys.path.append(str(Path(__file__).parent.parent / 'src'))

from data_masking import DataMasker

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MaskingPipeline:
    """
    Pipeline de mascaramento de dados sensíveis.
    
    Processa dados Bronze e aplica mascaramento antes do Silver layer.
    """
    
    # Colunas sensíveis por padrão (PII)
    PII_COLUMNS = {
        'cpf': 'mask_cpf',
        'email': 'mask_email',
        'investidor_id': 'mask_investor_id',
        'telefone': 'mask_phone',
        'nome_completo': 'hash_irreversible'
    }
    
    def __init__(
        self,
        minio_endpoint: str = "localhost:9000",
        minio_access_key: str = "minioadmin",
        minio_secret_key: str = "minioadmin",
        minio_secure: bool = False,
        masking_salt: Optional[str] = None
    ):
        """
        Inicializa o pipeline de mascaramento.
        
        Argumentos:
            minio_endpoint: Endpoint do MinIO
            minio_access_key: Access key do MinIO
            minio_secret_key: Secret key do MinIO
            minio_secure: Usar HTTPS
            masking_salt: Salt para hashing irreversível
        """
        try:
            # Cliente MinIO
            self.minio_client = Minio(
                minio_endpoint,
                access_key=minio_access_key,
                secret_key=minio_secret_key,
                secure=minio_secure
            )
            logger.info(f"[OK] Conectado ao MinIO: {minio_endpoint}")
            
            # dados Masker
            self.masker = DataMasker(salt=masking_salt)
            logger.info("[OK] DataMasker inicializado")
            
        except Exception as e:
            logger.error(f"[ERRO] Erro na inicialização: {e}")
            raise
    
    def detect_pii_columns(self, df: pd.DataFrame) -> Dict[str, str]:
        """
        Detecta colunas com dados sensíveis (PII) no DataFrame.
        
        Argumentos:
            df: DataFrame a ser analisado
        
        Retorna:
            Dict {coluna: método_mascaramento}
        """
        detected = {}
        
        for col in df.columns:
            col_lower = col.lower()
            
            # Verifica padrões conhecidos
            if 'cpf' in col_lower:
                detected[col] = 'mask_cpf'
            elif 'email' in col_lower or 'e-mail' in col_lower:
                detected[col] = 'mask_email'
            elif 'invest' in col_lower and 'id' in col_lower:
                detected[col] = 'mask_investor_id'
            elif 'telefone' in col_lower or 'phone' in col_lower:
                detected[col] = 'mask_phone'
            elif 'nome' in col_lower and ('completo' in col_lower or 'full' in col_lower):
                detected[col] = 'hash_irreversible'
        
        if detected:
            logger.warning(f"[AVISO] PII detectado: {list(detected.keys())}")
        
        return detected
    
    def apply_masking(
        self,
        df: pd.DataFrame,
        pii_columns: Optional[Dict[str, str]] = None,
        auto_detect: bool = True
    ) -> pd.DataFrame:
        """
        Aplica mascaramento ao DataFrame.
        
        Argumentos:
            df: DataFrame original
            pii_columns: Dict {coluna: método} para mascaramento manual
            auto_detect: Detectar PII automaticamente
        
        Retorna:
            DataFrame mascarado
        """
        df_masked = df.copy()
        masked_count = 0
        
        # automatico-detecção de PII
        if auto_detect:
            detected = self.detect_pii_columns(df)
            if pii_columns:
                pii_columns.update(detected)
            else:
                pii_columns = detected
        
        # Aplica mascaramento
        if pii_columns:
            for col, method in pii_columns.items():
                if col not in df_masked.columns:
                    logger.warning(f"[AVISO] Coluna '{col}' não encontrada")
                    continue
                
                try:
                    # Obtém método do masker
                    mask_func = getattr(self.masker, method)
                    
                    # Aplica mascaramento
                    df_masked[col] = df_masked[col].apply(
                        lambda x: mask_func(str(x)) if pd.notna(x) else x
                    )
                    masked_count += 1
                    logger.info(f"[OK] Coluna '{col}' mascarada: {method}")
                    
                except AttributeError:
                    logger.error(f"[ERRO] Método '{method}' não existe")
                except Exception as e:
                    logger.error(f"[ERRO] Erro ao mascarar '{col}': {e}")
        
        logger.info(f"[OK] Mascaramento completo: {masked_count} colunas")
        return df_masked
    
    def process_bronze_to_silver(
        self,
        bronze_bucket: str = "santander-bronze",
        silver_bucket: str = "santander-silver-masked",
        prefix: str = "",
        pii_columns: Optional[Dict[str, str]] = None
    ) -> int:
        """
        Processa dados Bronze aplicando mascaramento para Silver layer.
        
        Argumentos:
            bronze_bucket: Bucket Bronze
            silver_bucket: Bucket Silver (destino)
            prefix: Prefixo dos objetos
            pii_columns: Colunas PII para mascarar
        
        Retorna:
            Número de arquivos processados
        """
        try:
            # Lista objetos Parquet no Bronze
            objects = self.minio_client.list_objects(
                bronze_bucket,
                prefix=prefix,
                recursive=True
            )
            
            parquet_files = [
                obj.object_name for obj in objects
                if obj.object_name.endswith('.parquet')
            ]
            
            if not parquet_files:
                logger.warning(f"[AVISO] Nenhum Parquet em {bronze_bucket}/{prefix}")
                return 0
            
            logger.info(f" Processando {len(parquet_files)} arquivos...")
            
            processed = 0
            for obj_name in parquet_files:
                try:
                    # Download do Bronze
                    response = self.minio_client.get_object(bronze_bucket, obj_name)
                    df = pd.read_parquet(io.BytesIO(response.read()))
                    response.close()
                    response.release_conn()
                    
                    logger.info(f" Arquivo: {obj_name} ({len(df)} linhas)")
                    
                    # Aplica mascaramento
                    df_masked = self.apply_masking(df, pii_columns, auto_detect=True)
                    
                    # Upload para Silver
                    buffer = io.BytesIO()
                    df_masked.to_parquet(buffer, index=False)
                    buffer.seek(0)
                    
                    # Garante que bucket Silver existe
                    if not self.minio_client.bucket_exists(silver_bucket):
                        self.minio_client.make_bucket(silver_bucket)
                        logger.info(f"[OK] Bucket '{silver_bucket}' criado")
                    
                    self.minio_client.put_object(
                        silver_bucket,
                        obj_name,
                        buffer,
                        length=buffer.getbuffer().nbytes,
                        content_type='application/octet-stream'
                    )
                    
                    logger.info(f"[OK] Upload: {silver_bucket}/{obj_name}")
                    processed += 1
                    
                except Exception as e:
                    logger.error(f"[ERRO] Erro ao processar {obj_name}: {e}")
            
            logger.info(f"[OK] Pipeline concluído: {processed}/{len(parquet_files)} OK")
            return processed
            
        except S3Error as e:
            logger.error(f"[ERRO] Erro MinIO: {e}")
            raise
        except Exception as e:
            logger.error(f"[ERRO] Erro no pipeline: {e}")
            raise
    
    def get_masking_report(self, df_original: pd.DataFrame, df_masked: pd.DataFrame) -> Dict[str, Any]:
        """
        Gera relatório de mascaramento.
        
        Argumentos:
            df_original: DataFrame original
            df_masked: DataFrame mascarado
        
        Retorna:
            Dict com métricas de mascaramento
        """
        changed_cols = []
        
        for col in df_original.columns:
            if col in df_masked.columns:
                if not df_original[col].equals(df_masked[col]):
                    changed_cols.append(col)
        
        return {
            "total_rows": len(df_original),
            "total_columns": len(df_original.columns),
            "masked_columns": len(changed_cols),
            "masked_column_names": changed_cols,
            "masking_rate": round(len(changed_cols) / len(df_original.columns) * 100, 2),
            "timestamp": datetime.now().isoformat()
        }


def main():
    """
    Exemplo de uso do Masking Pipeline.
    """
    print("[SEGURANCA] Data Masking Pipeline - LGPD Compliance")
    print("=" * 60)
    
    try:
        # Inicializa pipeline
        pipeline = MaskingPipeline(masking_salt="santander-secret-salt-2026")
        
        # Processarara Bronze → Silver com mascaramento
        print("\n1⃣ Processando Bronze → Silver (com mascaramento)...")
        processed = pipeline.process_bronze_to_silver(
            bronze_bucket="santander-bronze",
            silver_bucket="santander-silver-masked",
            pii_columns=None  # Auto-detecção
        )
        
        print(f"\n[OK] Pipeline concluído: {processed} arquivos processados")
        print("[SEGURANCA] Dados sensíveis mascarados com sucesso!")
        
    except Exception as e:
        print(f"\n[ERRO] Erro: {e}")
        raise


if __name__ == "__main__":
    main()
