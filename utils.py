"""
Funções utilitárias para pipeline de dados
"""

import logging
import time
from functools import wraps
from typing import Callable, Any, Optional

logger = logging.getLogger(__name__)


def retry_on_error(
    max_attempts: int = 3,
    wait_time: int = 2,
    backoff: float = 1.0
):
    """
    Decorator para retry automático com backoff exponencial.
    
    Args:
        max_attempts: Número máximo de tentativas
        wait_time: Tempo inicial de espera em segundos
        backoff: Multiplicador de backoff (ex: 1.0 = linear, 2.0 = exponencial)
    
    Example:
        @retry_on_error(max_attempts=3, wait_time=2)
        def api_call():
            return requests.get(url)
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            current_wait = wait_time
            last_exception = None
            
            for attempt in range(1, max_attempts + 1):
                try:
                    logger.debug(f"Tentativa {attempt}/{max_attempts} para {func.__name__}")
                    return func(*args, **kwargs)
                    
                except Exception as e:
                    last_exception = e
                    
                    if attempt == max_attempts:
                        logger.error(
                            f"Falha após {max_attempts} tentativas em {func.__name__}: {e}",
                            exc_info=True
                        )
                        raise
                    
                    logger.warning(
                        f"{func.__name__} falhou (tentativa {attempt}), "
                        f"aguardando {current_wait}s antes de retry. Erro: {e}"
                    )
                    
                    time.sleep(current_wait)
                    current_wait = int(current_wait * backoff)
            
            if last_exception:
                raise last_exception
        
        return wrapper
    return decorator


def validate_dataframe(
    df,
    min_rows: int = 1,
    required_columns: Optional[list] = None
) -> bool:
    """
    Valida um DataFrame Pandas.
    
    Args:
        df: DataFrame para validar
        min_rows: Número mínimo de linhas esperadas
        required_columns: Lista de colunas obrigatórias
    
    Returns:
        True se válido, False caso contrário
    """
    if df.empty:
        logger.error("DataFrame vazio")
        return False
    
    if len(df) < min_rows:
        logger.error(f"DataFrame tem {len(df)} linhas, esperado mínimo {min_rows}")
        return False
    
    if required_columns:
        missing = set(required_columns) - set(df.columns)
        if missing:
            logger.error(f"Colunas obrigatórias ausentes: {missing}")
            return False
    
    logger.debug(f"DataFrame válido: {len(df)} linhas, {len(df.columns)} colunas")
    return True


def log_data_summary(df, source_name: str) -> None:
    """
    Registra resumo de um DataFrame.
    
    Args:
        df: DataFrame Pandas
        source_name: Nome descritivo da fonte
    """
    if df.empty:
        logger.warning(f"{source_name}: DataFrame vazio")
        return
    
    logger.info(
        f"{source_name}: {len(df)} registros, {len(df.columns)} colunas. "
        f"Colunas: {', '.join(df.columns)}"
    )


def safe_column_rename(df, column_map: dict) -> tuple:
    """
    Renomeia colunas com logging detalhado.
    
    Args:
        df: DataFrame Pandas
        column_map: Dicionário de mapeamento {old: new}
    
    Returns:
        Tupla (df_renomeado, renamed_cols, skipped_cols)
    """
    renamed = []
    skipped = []
    
    for old_col, new_col in column_map.items():
        if old_col in df.columns:
            df = df.rename(columns={old_col: new_col})
            renamed.append(f"{old_col} → {new_col}")
        else:
            skipped.append(old_col)
    
    if renamed:
        logger.debug(f"Colunas renomeadas: {renamed}")
    if skipped:
        logger.debug(f"Colunas não encontradas: {skipped}")
    
    return df, renamed, skipped
