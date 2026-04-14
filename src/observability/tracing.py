"""
Tracing Distribuído com OpenTelemetry e Jaeger
================================================

Implementa rastreamento end-to-end de todas as operações do pipeline de dados.
Permite visualização de latência, identificação de bottlenecks e debug de problemas.

Arquitetura:
-----------
┌─────────────┐
│   FastAPI   │──┐
│(API Layer)  │  │
└─────────────┘  │
                 │ W3C Trace Context
┌─────────────┐  │ (trace_id propagation)
│   Kafka     │──┤
│(Streaming)  │  │
└─────────────┘  │
                 │
┌─────────────┐  │
│ PostgreSQL  │──┤
│  (Batch)    │  │
└─────────────┘  │
                 ▼
          ┌───────────┐
          │  Jaeger   │
          │ (Backend) │
          └───────────┘
                │
                ▼
          ┌───────────┐
          │Jaeger UI  │
          │:16686     │
          └───────────┘

Autor: Time de Engenharia de Dados
Data: 2026-02-13
GAP: GAP-006 - Observabilidade Completa
"""

import os
import logging
from typing import Optional, Dict, Any, Callable
from functools import wraps
from contextlib import contextmanager

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource, SERVICE_NAME, SERVICE_VERSION
from opentelemetry.trace import Status, StatusCode
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

logger = logging.getLogger(__name__)


# ============================================================================
# CONFIGURAÇÃO GLOBAL DO TRACING
# ============================================================================

def setup_tracing(
    service_name: str = "santander-data-pipeline",
    service_version: str = "1.0.0",
    jaeger_endpoint: str = "http://localhost:4317",
    environment: str = "development"
) -> TracerProvider:
    """
    Inicializa o sistema de tracing distribuído OpenTelemetry.
    
    Configuração:
    ------------
    - Service name: Identifica o serviço no Jaeger UI
    - Resource attributes: Metadados do serviço (versão, env, host)
    - Exporter: OTLP gRPC para Jaeger
    - Processor: Batch processing para performance
    - Propagator: W3C Trace Context para propagação entre serviços
    
    Argumentos:
        service_name: Nome do serviço (aparece no Jaeger)
        service_version: Versão do serviço
        jaeger_endpoint: Endpoint do Jaeger OTLP collector
        environment: Ambiente (dev/staging/prod)
    
    Retorna:
        TracerProvider configurado
        
    Exemplo:
        >>> setup_tracing("batch-etl", "1.0.0")
        >>> tracer = trace.get_tracer(__name__)
        >>> with tracer.start_as_current_span("process_batch"):
        ...     process_data()
    """
    logger.info(f"Inicializando tracing para serviço: {service_name}")
    
    # Resource: Metadados do serviço
    resource = Resource.create({
        SERVICE_NAME: service_name,
        SERVICE_VERSION: service_version,
        "deployment.environment": environment,
        "host.name": os.getenv("HOSTNAME", "localhost"),
        "service.namespace": "santander-academy",
        "service.instance.id": os.getenv("INSTANCE_ID", "local-1")
    })
    
    # Provider: Gerencia todos os tracers
    provider = TracerProvider(resource=resource)
    
    # Exporter: Envia spans para Jaeger via OTLP
    otlp_exporter = OTLPSpanExporter(
        endpoint=jaeger_endpoint,
        insecure=True  # Para desenvolvimento local
    )
    
    # Processaror: Batch processando para não bloquear operações
    # Envia spans em lotes (max 512 spans ou a cada 5 segundos)
    span_processor = BatchSpanProcessor(
        otlp_exporter,
        max_queue_size=2048,
        schedule_delay_millis=5000,
        max_export_batch_size=512
    )
    
    provider.add_span_processor(span_processor)
    
    # Registrar globalmente
    trace.set_tracer_provider(provider)
    
    logger.info(f"Tracing configurado: {service_name} -> {jaeger_endpoint}")
    logger.info(f"Jaeger UI: http://localhost:16686")
    
    return provider


def get_tracer(name: str) -> trace.Tracer:
    """
    Obtém um tracer para o módulo especificado.
    
    Convenção:
    ---------
    - Use __name__ como parâmetro para identificar o módulo
    - Cada módulo deve ter seu próprio tracer
    - Facilita filtragem no Jaeger UI
    
    Argumentos:
        name: Nome do tracer (geralmente __name__)
    
    Retorna:
        Tracer configurado
        
    Exemplo:
        >>> tracer = get_tracer(__name__)
        >>> with tracer.start_as_current_span("process_data"):
        ...     # Seu código aqui
        ...     pass
    """
    return trace.get_tracer(name)


# ============================================================================
# DECORATORS PARA TRACING AUTOMÁTICO
# ============================================================================

def trace_function(
    operation_name: Optional[str] = None,
    attributes: Optional[Dict[str, Any]] = None
) -> Callable:
    """
    Decorator para adicionar tracing automático a funções síncronas.
    
    Funcionalidade:
    --------------
    - Cria span automaticamente ao entrar na função
    - Captura exceptions e marca como erro no span
    - Adiciona atributos customizados ao span
    - Registra duração da execução
    
    Argumentos:
        operation_name: Nome da operação (default: nome da função)
        attributes: Atributos adicionais para o span
    
    Exemplo:
        >>> @trace_function(operation_name="extract_yahoo_finance")
        ... def extract_data(ticker: str) -> pd.DataFrame:
        ...     # Seu código aqui
        ...     return df
        
        # No Jaeger UI você verá:
        # Span: extract_yahoo_finance
        # Duration: 150ms
        # Atributos: ticker=PETR4.SA
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Nome da operação: customizado ou nome da função
            op_name = operation_name or f"{func.__module__}.{func.__name__}"
            
            # Obtém tracer do módulo da função
            tracer = trace.get_tracer(func.__module__)
            
            # Cria span e executa função
            with tracer.start_as_current_span(op_name) as span:
                # Adiciona atributos customizados
                if attributes:
                    for key, value in attributes.items():
                        span.set_attribute(key, value)
                
                # Adiciona argumentos da função como atributos (se simples)
                try:
                    for i, arg in enumerate(args[:3]):  # Apenas primeiros 3 args
                        if isinstance(arg, (str, int, float, bool)):
                            span.set_attribute(f"arg.{i}", str(arg))
                    
                    for key, value in list(kwargs.items())[:5]:  # Apenas primeiros 5 kwargs
                        if isinstance(value, (str, int, float, bool)):
                            span.set_attribute(f"param.{key}", str(value))
                except Exception:
                    pass  # Ignora erros ao adicionar atributos
                
                try:
                    # Executa função
                    result = func(*args, **kwargs)
                    
                    # Marca span como sucesso
                    span.set_status(Status(StatusCode.OK))
                    
                    return result
                    
                except Exception as e:
                    # Captura exceção e marca span como erro
                    span.set_status(
                        Status(StatusCode.ERROR, f"{type(e).__name__}: {str(e)}")
                    )
                    span.record_exception(e)
                    
                    # Adiciona atributos de erro
                    span.set_attribute("error", True)
                    span.set_attribute("error.type", type(e).__name__)
                    span.set_attribute("error.message", str(e))
                    
                    # Re-raise excecao
                    raise
        
        return wrapper
    return decorator


def trace_async_function(
    operation_name: Optional[str] = None,
    attributes: Optional[Dict[str, Any]] = None
) -> Callable:
    """
    Decorator para adicionar tracing automático a funções assíncronas.
    
    Similar ao trace_function, mas para async/await.
    
    Argumentos:
        operation_name: Nome da operação (default: nome da função)
        attributes: Atributos adicionais para o span
    
    Exemplo:
        >>> @trace_async_function(operation_name="fetch_api_data")
        ... async def fetch_data(url: str) -> dict:
        ...     async with httpx.AsyncClient() as client:
        ...         response = await client.get(url)
        ...         return response.json()
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            op_name = operation_name or f"{func.__module__}.{func.__name__}"
            tracer = trace.get_tracer(func.__module__)
            
            with tracer.start_as_current_span(op_name) as span:
                if attributes:
                    for key, value in attributes.items():
                        span.set_attribute(key, value)
                
                try:
                    result = await func(*args, **kwargs)
                    span.set_status(Status(StatusCode.OK))
                    return result
                    
                except Exception as e:
                    span.set_status(
                        Status(StatusCode.ERROR, f"{type(e).__name__}: {str(e)}")
                    )
                    span.record_exception(e)
                    span.set_attribute("error", True)
                    span.set_attribute("error.type", type(e).__name__)
                    raise
        
        return wrapper
    return decorator


# ============================================================================
# CONTEXT MANAGER PARA SPANS CUSTOMIZADOS
# ============================================================================

@contextmanager
def create_span(
    tracer: trace.Tracer,
    operation_name: str,
    attributes: Optional[Dict[str, Any]] = None,
    kind: trace.SpanKind = trace.SpanKind.INTERNAL
):
    """
    Context manager para criar spans customizados.
    
    Tipos de Span (SpanKind):
    -------------------------
    - INTERNAL: Operação interna (default)
    - SERVER: Requisição recebida (API endpoint)
    - CLIENT: Requisição enviada (HTTP request, query SQL)
    - PRODUCER: Produção de mensagem (Kafka producer)
    - CONSUMER: Consumo de mensagem (Kafka consumer)
    
    Argumentos:
        tracer: Tracer instance
        operation_name: Nome da operação
        attributes: Atributos do span
        kind: Tipo de span
    
    Exemplo:
        >>> tracer = get_tracer(__name__)
        >>> with create_span(tracer, "process_batch", {"batch_id": 123}):
        ...     # Operação rastreada
        ...     process_data()
    """
    with tracer.start_as_current_span(operation_name, kind=kind) as span:
        if attributes:
            for key, value in attributes.items():
                span.set_attribute(key, str(value))
        
        try:
            yield span
            span.set_status(Status(StatusCode.OK))
        except Exception as e:
            span.set_status(Status(StatusCode.ERROR, str(e)))
            span.record_exception(e)
            raise


# ============================================================================
# UTILITÁRIOS
# ============================================================================

def add_span_attributes(span: trace.Span, attributes: Dict[str, Any]) -> None:
    """
    Adiciona múltiplos atributos a um span existente.
    
    Atributos úteis:
    ---------------
    - db.system: "postgresql", "redis", "kafka"
    - db.statement: Query SQL executada
    - db.operation: "SELECT", "INSERT", "UPDATE"
    - kafka.topic: Nome do tópico Kafka
    - kafka.partition: Partição Kafka
    - http.method: "GET", "POST"
    - http.status_code: 200, 404, 500
    - batch.size: Número de registros processados
    - error: true/false
    
    Argumentos:
        span: Span ativo
        attributes: Dicionário de atributos
    
    Exemplo:
        >>> span = trace.get_current_span()
        >>> add_span_attributes(span, {
        ...     "db.system": "postgresql",
        ...     "db.statement": "SELECT * FROM stocks",
        ...     "batch.size": 1000
        ... })
    """
    for key, value in attributes.items():
        if value is not None:
            span.set_attribute(key, str(value))


def get_current_trace_id() -> Optional[str]:
    """
    Obtém o trace ID do span ativo atual.
    
    Útil para:
    ----------
    - Correlação com logs (incluir trace_id nos logs)
    - Debug (saber qual trace investigar no Jaeger)
    - Métricas (associar métricas com traces)
    
    Retorna:
        Trace ID em formato hexadecimal ou None
    
    Exemplo:
        >>> trace_id = get_current_trace_id()
        >>> logger.info(f"Processando batch", extra={"trace_id": trace_id})
        # Log: Processando batch [trace_id=a1b2c3d4e5f6...]
    """
    span = trace.get_current_span()
    if span and span.get_span_context().is_valid:
        return format(span.get_span_context().trace_id, '032x')
    return None


def inject_trace_context(carrier: Dict[str, str]) -> None:
    """
    Injeta o contexto de tracing atual em um dicionário carrier.
    
    Usado para propagar trace context entre serviços via HTTP headers,
    Kafka headers, ou qualquer mecanismo de transporte.
    
    Argumentos:
        carrier: Dicionário que receberá os headers do trace context
    
    Exemplo:
        >>> # Propagar para HTTP request
        >>> headers = {}
        >>> inject_trace_context(headers)
        >>> response = requests.get(url, headers=headers)
        
        >>> # Propagar para Kafka message
        >>> kafka_headers = {}
        >>> inject_trace_context(kafka_headers)
        >>> producer.send(topic, value=data, headers=list(kafka_headers.items()))
    """
    propagator = TraceContextTextMapPropagator()
    propagator.inject(carrier)


def extract_trace_context(carrier: Dict[str, str]) -> None:
    """
    Extrai o contexto de tracing de um dicionário carrier.
    
    Usado para continuar um trace iniciado em outro serviço.
    
    Argumentos:
        carrier: Dicionário contendo os headers do trace context
    
    Exemplo:
        >>> # Extrair de HTTP request
        >>> headers = request.headers
        >>> extract_trace_context(dict(headers))
        
        >>> # Extrair de Kafka message
        >>> kafka_headers = dict(message.headers)
        >>> extract_trace_context(kafka_headers)
    """
    propagator = TraceContextTextMapPropagator()
    context = propagator.extract(carrier)
    trace.set_span_in_context(trace.get_current_span(), context)


# ============================================================================
# INICIALIZAÇÃO CONDICIONAL
# ============================================================================

# Se JAEGER_ENABLED=true no .env, inicializa automaticamente
if os.getenv("JAEGER_ENABLED", "false").lower() == "true":
    try:
        setup_tracing()
        logger.info("✓ Tracing inicializado automaticamente via JAEGER_ENABLED=true")
    except Exception as e:
        logger.warning(f"Falha ao inicializar tracing automaticamente: {e}")
