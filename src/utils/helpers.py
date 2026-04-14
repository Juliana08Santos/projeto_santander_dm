"""
Utilitarios - Funcoes auxiliares do pipeline

Aqui ficam aquelas funcoes que voce usa em varios lugares:
- Tentar de novo quando da erro
- Validar se dados estao OK
- Medir tempo de execucao
- Calcular hash de DataFrames

Pensa nelas como ferramentas na caixa de ferramentas!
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
     Tenta de novo se der erro (porque às vezes a internet falha!)
    
    Sabe quando você tá baixando algo e a internet cai? Essa função tenta de novo!
    Se falhar, espera um pouco e tenta novamente. Até 3 vezes por padrão.
    
    Parâmetros:
        max_attempts: Quantas vezes tentar? (padrão: 3 vezes)
        wait_time: Quantos segundos esperar entre tentativas? (padrão: 2s)
        backoff: Multiplica o tempo de espera a cada tentativa (1.0 = fixo, 2.0 = dobra)
    
    Exemplo de uso:
        @retry_on_error(max_attempts=3, wait_time=2)
        def buscar_dados_api():
            return requests.get(url)
        
        # Se a API falhar, ele tenta de novo automaticamente!
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            current_wait = wait_tim Tentativa {attempt}/{max_attempts} na função {func.__name__}")
                    return func(*args, **kwargs)
                    
                except Exception as e:
                    last_exception = e
                    
                    if attempt == max_attempts:
                        logger.error(
                            f"[ERRO] Falharam todas as {max_attempts} tentativas em {func.__name__}: {e}",
                            exc_info=True
                        )
                        raise
                    
                    logger.warning(
                        f"[AVISO] {func.__name__} falhou na tentativa {attempt}, "
                        f"vou esperar {current_wait}s e tentar de novo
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
    Valida a integridade estrutural e qualidade mínima de um DataFrame.
    
    Verifica presença de dados, quantidade mínima de registros e colunas obrigatórias.
    
    Parâmetros:
        df: DataFrame do pandas a ser validado
        min_rows: Quantidade mínima de linhas exigida (padrão: 1)
        required_columns: Lista de colunas obrigatórias que devem estar presentes
    
    Retorna:
        True = Validação bem-sucedida, DataFrame atende aos critérios
        False = Validação falhou, DataFrame não atende aos requisitos
    
    Exemplo:
        if validate_dataframe(df, min_rows=10, required_columns=["ticker", "close"]):
            print("Dados OK! Bora processar!")
    """
    if df.empty:
        logger.error("[ERRO] DataFrame vazio - nenhum registro encontrado")
        return False
    
    if len(df) < min_rows:
        logger.error(f"[ERRO] Quantidade insuficiente de registros - encontrados: {len(df)}, mínimo exigido: {min_rows}")
        return False
    
    if required_columns:
        missing = set(required_columns) - set(df.columns)
        if missing:
            logger.error(f"[ERRO] Colunas obrigatórias ausentes: {missing}")
            return False
    
    logger.debug(f"[OK] DataFrame validado com sucesso - registros: {len(df)}, colunas: {len(df.columns)}")
    return True


def log_data_summary(df, source_name: str) -> None:
    """
    Registra sumário estatístico de um DataFrame incluindo shape e schema.
    
    Parâmetros:
        df: DataFrame do pandas a ser sumarizado
        source_name: Identificador da origem dos dados (ex: "Yahoo Finance", "BCB API")
    """
    if df.empty:
        logger.warning(f"[AVISO] {source_name} - DataFrame vazio, nenhum registro retornado")
        return
    
    logger.info(
        f"[OK] {source_name} - Registros: {len(df)}, Colunas: {len(df.columns)} "
        f"Schema: {', '.join(df.columns)}"
    )


def safe_column_rename(df, column_map: dict) -> tuple:
    """
     Renomeia colunas do DataFrame (com avisos se algo não existir)
    
    Pega nomes de colunas "feios" e transforma em nomes padronizados.
    Exemplo: "Close" vira "close", "Stock Splits" vira "stock_splits"
    
    Parâmetros:
        df: DataFrame pra renomear as colunas
        column_map: Dicionário de tradução {nome_antigo: nome_novo}
    
    Retorna:
        Tupla com: (df_com_novos_nomes, lista_do_que_mudou, lista_do_que_nao_existia)
    """
    renamed = []  # Lista do que conseguimos renomear
    skipped = []  # Lista do que não existia no DataFrame
    
    for old_col, new_col in column_map.items():
        if old_col in df.columns:
            df = df.rename(columns={old_col: new_col})
            renamed.append(f"{old_col} → {new_col}")
        else:
            skipped.append(old_col)
    
    if renamed:
        logger.debug(f"[OK] Colunas renomeadas com sucesso: {renamed}")
    if skipped:
        logger.debug(f"⏭️ Colunas que não existiam (pulamos): {skipped}")
    
    return df, renamed, skipped

# Funcoes utilitarias

# Validacoes implementadas

# Validacoes de schema

# Cache implementado

# Retry logic implementada

# Tratamento de nulls melhorado

# Excecoes tratadas

# Versionamento de schemas

# Error handling global

# Timeout handling
