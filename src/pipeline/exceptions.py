"""
Custom Exceptions for Pipeline Operations

Hierarquia de exceções para facilitar tratamento específico
e logging estruturado de erros no pipeline.

Design:
- PipelineException: Base class para todas as exceções
- Subclasses específicas por módulo (Kafka, MinIO, Processing)
- Mensagens de erro descritivas com contexto
"""


class PipelineException(Exception):
    """
    Base exception para todos os erros do pipeline.
    
    Permite capturar qualquer erro do pipeline com:
        except PipelineException as e:
            logger.error(f"Pipeline failed: {e}")
    """
    pass


# ==================== CONEXÃO E INFRAESTRUTURA ====================

class ConnectionError(PipelineException):
    """Erro ao conectar em serviços externos (Kafka, MinIO, etc)"""
    pass


class KafkaConnectionError(ConnectionError):
    """Erro específico de conexão com Kafka broker"""
    
    def __init__(self, broker: str, original_error: Exception = None):
        self.broker = broker
        self.original_error = original_error
        message = (
            f"Falha ao conectar no Kafka broker '{broker}'. "
            f"Verifique se o container está rodando: docker ps | grep kafka"
        )
        if original_error:
            message += f"\nErro original: {original_error}"
        super().__init__(message)


class MinIOConnectionError(ConnectionError):
    """Erro específico de conexão com MinIO"""
    
    def __init__(self, endpoint: str, original_error: Exception = None):
        self.endpoint = endpoint
        self.original_error = original_error
        message = (
            f"Falha ao conectar no MinIO endpoint '{endpoint}'. "
            f"Verifique credenciais e se o container está rodando."
        )
        if original_error:
            message += f"\nErro original: {original_error}"
        super().__init__(message)


class ObservabilityStartupError(PipelineException):
    """Erro ao inicializar sistema de observabilidade (Prometheus exporter)"""
    pass


# ==================== PROCESSAMENTO DE DADOS ====================

class DataProcessingError(PipelineException):
    """Erro durante processamento de dados (Bronze/Silver/Gold)"""
    pass


class DataValidationError(DataProcessingError):
    """Erro de validação de dados (schema, regras de negócio)"""
    
    def __init__(self, layer: str, validation_type: str, details: str):
        self.layer = layer
        self.validation_type = validation_type
        message = (
            f"Validação falhou na camada {layer} ({validation_type}): {details}"
        )
        super().__init__(message)


class EmptyDataError(DataProcessingError):
    """Erro quando dataset está vazio quando não deveria estar"""
    
    def __init__(self, layer: str, expected_min_rows: int = 1):
        self.layer = layer
        self.expected_min_rows = expected_min_rows
        message = (
            f"Dataset vazio na camada {layer}. "
            f"Esperado pelo menos {expected_min_rows} linha(s)."
        )
        super().__init__(message)


class PriceColumnNotFoundError(DataProcessingError):
    """Erro quando não encontra coluna de preço nos dados"""
    
    def __init__(self, available_columns: list):
        self.available_columns = available_columns
        message = (
            f"Coluna de preço não encontrada. "
            f"Colunas disponíveis: {', '.join(available_columns)}"
        )
        super().__init__(message)


# ==================== STORAGE ====================

class StorageError(PipelineException):
    """Erro relacionado a operações de storage (upload, download, etc)"""
    pass


class BucketNotFoundError(StorageError):
    """Erro quando bucket não existe"""
    
    def __init__(self, bucket_name: str):
        self.bucket_name = bucket_name
        message = f"Bucket '{bucket_name}' não encontrado no MinIO"
        super().__init__(message)


class UploadError(StorageError):
    """Erro durante upload de arquivo"""
    
    def __init__(self, bucket: str, path: str, original_error: Exception = None):
        self.bucket = bucket
        self.path = path
        self.original_error = original_error
        message = f"Falha ao fazer upload para {bucket}/{path}"
        if original_error:
            message += f"\nErro: {original_error}"
        super().__init__(message)


# ==================== CONFIGURAÇÃO ====================

class ConfigurationError(PipelineException):
    """Erro de configuração (variáveis de ambiente, arquivos de config, etc)"""
    pass


class MissingConfigError(ConfigurationError):
    """Erro quando configuração obrigatória está faltando"""
    
    def __init__(self, config_key: str):
        self.config_key = config_key
        message = (
            f"Configuração obrigatória '{config_key}' não encontrada. "
            f"Verifique o arquivo .env ou variáveis de ambiente."
        )
        super().__init__(message)


# ==================== TIMEOUT ====================

class TimeoutError(PipelineException):
    """Erro quando operação excede tempo limite"""
    
    def __init__(self, operation: str, timeout_seconds: float):
        self.operation = operation
        self.timeout_seconds = timeout_seconds
        message = (
            f"Timeout na operação '{operation}' "
            f"(limite: {timeout_seconds}s)"
        )
        super().__init__(message)
