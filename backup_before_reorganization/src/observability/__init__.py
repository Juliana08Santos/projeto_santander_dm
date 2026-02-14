"""
Observabilidade - Tracing Distribuído, Métricas e Logs
Módulo para rastreamento end-to-end de requests através da arquitetura Lambda
"""

from .tracing import (
    setup_tracing,
    get_tracer,
    trace_function,
    trace_async_function,
    add_span_attributes,
    get_current_trace_id
)

from .instrumentation import (
    instrument_all,
    instrument_fastapi,
    instrument_kafka,
    instrument_postgresql,
    instrument_redis,
    instrument_requests,
    instrument_component
)

__all__ = [
    # Tracing básico
    'setup_tracing',
    'get_tracer',
    'trace_function',
    'trace_async_function',
    'add_span_attributes',
    'get_current_trace_id',
    # Instrumentação automática
    'instrument_all',
    'instrument_fastapi',
    'instrument_kafka',
    'instrument_postgresql',
    'instrument_redis',
    'instrument_requests',
    'instrument_component'
]
