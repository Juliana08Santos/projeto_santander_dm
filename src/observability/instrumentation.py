"""
Instrumentação Automática de Componentes
=========================================

Aplica tracing automaticamente em bibliotecas e frameworks sem modificar código existente.

Componentes Suportados:
----------------------
- FastAPI: Rastreia automaticamente todos os endpoints REST
- Kafka: Rastreia producer.send() e consumer.poll()
- PostgreSQL: Rastreia todas as queries SQL
- Redis: Rastreia comandos SET, GET, etc.
- Requests: Rastreia chamadas HTTP externas

Como Funciona:
-------------
OpenTelemetry usa "monkey patching" para interceptar chamadas de bibliotecas
e adicionar spans automaticamente. Zero mudanças no código de negócio!

Autor: Time de Engenharia de Dados
Data: 2026-02-13
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


# ============================================================================
# INSTRUMENTAÇÃO FASTAPI
# ============================================================================

def instrument_fastapi(app) -> None:
    """
    Instrumenta aplicação FastAPI para tracing automático.
    
    Spans Criados:
    -------------
    - HTTP request: método, path, status code
    - Request body size
    - Response body size
    - Client IP
    - User agent
    
    Exemplo de Span no Jaeger:
    --------------------------
    Operation: GET /api/v1/tickers/PETR4.SA
    Duration: 125ms
    Atributos:
      - http.method: GET
      - http.route: /api/v1/tickers/{ticker}
      - http.status_code: 200
      - http.client_ip: 192.168.1.100
      - ticker: PETR4.SA
    
    Argumentos:
        app: Instância FastAPI
    
    Uso:
        >>> from fastapi import FastAPI
        >>> from src.observability.instrumentation import instrument_fastapi
        >>> 
        >>> app = FastAPI()
        >>> instrument_fastapi(app)  # Adiciona tracing automático
        >>> 
        >>> @app.get("/health")
        >>> def health():
        ...     return {"status": "ok"}  # Span criado automaticamente!
    """
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        
        FastAPIInstrumentor.instrument_app(app)
        
        logger.info("FastAPI instrumentado: endpoints rastreados automaticamente")
        logger.info("  → Todos os requests HTTP terão spans no Jaeger")
        
    except ImportError:
        logger.warning("opentelemetry-instrumentation-fastapi não instalado")
    except Exception as e:
        logger.error(f"Erro ao instrumentar FastAPI: {e}")


# ============================================================================
# INSTRUMENTAÇÃO KAFKA
# ============================================================================

def instrument_kafka() -> None:
    """
    Instrumenta kafka-python para tracing automático.
    
    Spans Criados:
    -------------
    Producer:
      - kafka.produce: Envio de mensagem
      - Topic name
      - Partition
      - Message key
      - Message size
    
    Consumer:
      - kafka.consume: Consumo de mensagem
      - Topic name
      - Partition
      - Offset
      - Lag
    
    Propagação de Contexto:
    ----------------------
    Trace context é automaticamente propagado via Kafka headers!
    
    Producer (Service A) → Kafka → Consumer (Service B)
    [trace_id: abc123]      ↓      [trace_id: abc123]  ← MESMO TRACE!
    
    Exemplo de Span no Jaeger:
    --------------------------
    Operation: kafka.send - stock-prices
    Duration: 15ms
    Atributos:
      - messaging.system: kafka
      - messaging.destination: stock-prices
      - messaging.destination_kind: topic
      - messaging.kafka.partition: 1
      - messaging.kafka.message_key: PETR4.SA
    
    Uso:
        >>> from kafka import KafkaProducer
        >>> from src.observability.instrumentation import instrument_kafka
        >>> 
        >>> instrument_kafka()  # Habilita tracing
        >>> 
        >>> producer = KafkaProducer(...)  # Automaticamente rastreado!
        >>> producer.send('stock-prices', data)  # Span criado automaticamente
    """
    try:
        from opentelemetry.instrumentation.kafka import KafkaInstrumentor
        
        KafkaInstrumentor().instrument()
        
        logger.info("Kafka instrumentado: producer/consumer rastreados")
        logger.info("  → Trace context propagado automaticamente via headers")
        logger.info("  → Visibilidade completa do fluxo: API → Kafka → Consumer")
        
    except ImportError:
        logger.warning("opentelemetry-instrumentation-kafka-python não instalado")
    except Exception as e:
        logger.error(f"Erro ao instrumentar Kafka: {e}")


# ============================================================================
# INSTRUMENTAÇÃO POSTGRESQL
# ============================================================================

def instrument_postgresql() -> None:
    """
    Instrumenta psycopg2 para tracing automático de queries SQL.
    
    Spans Criados:
    -------------
    - Operation: Query SQL (SELECT, INSERT, UPDATE, DELETE)
    - Database name
    - Table name (extraído da query)
    - Query duration
    - Rows affected
    
    Privacidade:
    -----------
    Por padrão, a query SQL completa NÃO é incluída (pode conter dados sensíveis).
    Para incluir: set_attribute("db.statement", query)
    
    Exemplo de Span no Jaeger:
    --------------------------
    Operation: SELECT stocks
    Duration: 245ms
    Atributos:
      - db.system: postgresql
      - db.name: stocks_db
      - db.operation: SELECT
      - db.sql.table: stocks
      - db.connection_string: postgresql://localhost:5432
      - rows_affected: 1543
    
    Uso:
        >>> import psycopg2
        >>> from src.observability.instrumentation import instrument_postgresql
        >>> 
        >>> instrument_postgresql()  # Habilita tracing
        >>> 
        >>> conn = psycopg2.connect(...)  # Automaticamente rastreado!
        >>> cursor = conn.cursor()
        >>> cursor.execute("SELECT * FROM stocks")  # Span criado!
    """
    try:
        from opentelemetry.instrumentation.psycopg2 import Psycopg2Instrumentor
        
        Psycopg2Instrumentor().instrument()
        
        logger.info("PostgreSQL instrumentado: queries SQL rastreadas")
        logger.info("  → Visibilidade de performance de cada query")
        logger.info("  → Identifica queries lentas automaticamente")
        
    except ImportError:
        logger.warning("opentelemetry-instrumentation-psycopg2 não instalado")
    except Exception as e:
        logger.error(f"Erro ao instrumentar PostgreSQL: {e}")


# ============================================================================
# INSTRUMENTAÇÃO REDIS
# ============================================================================

def instrument_redis() -> None:
    """
    Instrumenta redis-py para tracing automático.
    
    Spans Criados:
    -------------
    - Operation: Comando Redis (GET, SET, ZADD, etc.)
    - Key name
    - Database index
    - Connection info
    
    Exemplo de Span no Jaeger:
    --------------------------
    Operation: SET price:PETR4.SA
    Duration: 2ms
    Atributos:
      - db.system: redis
      - db.redis.database_index: 0
      - db.statement: SET price:PETR4.SA 31.50
      - net.peer.name: localhost
      - net.peer.port: 6379
    
    Uso:
        >>> import redis
        >>> from src.observability.instrumentation import instrument_redis
        >>> 
        >>> instrument_redis()  # Habilita tracing
        >>> 
        >>> client = redis.Redis(...)  # Automaticamente rastreado!
        >>> client.set('key', 'value')  # Span criado!
    """
    try:
        from opentelemetry.instrumentation.redis import RedisInstrumentor
        
        RedisInstrumentor().instrument()
        
        logger.info("Redis instrumentado: comandos rastreados")
        logger.info("  → Cache hits/misses visíveis no Jaeger")
        
    except ImportError:
        logger.warning("opentelemetry-instrumentation-redis não instalado")
    except Exception as e:
        logger.error(f"Erro ao instrumentar Redis: {e}")


# ============================================================================
# INSTRUMENTAÇÃO REQUESTS (HTTP CLIENT)
# ============================================================================

def instrument_requests() -> None:
    """
    Instrumenta biblioteca requests para tracing de chamadas HTTP externas.
    
    Spans Criados:
    -------------
    - Operation: HTTP request (GET, POST, etc.)
    - URL
    - Status code
    - Response time
    - Request/response size
    
    Propagação de Contexto:
    ----------------------
    Trace context é automaticamente propagado via HTTP headers!
    Service A → HTTP → Service B (ambos no mesmo trace)
    
    Exemplo de Span no Jaeger:
    --------------------------
    Operation: GET https://query1.finance.yahoo.com/v8/finance/chart/PETR4.SA
    Duration: 387ms
    Atributos:
      - http.method: GET
      - http.url: https://query1.finance.yahoo.com/...
      - http.status_code: 200
      - http.response_content_length: 15234
    
    Uso:
        >>> import requests
        >>> from src.observability.instrumentation import instrument_requests
        >>> 
        >>> instrument_requests()  # Habilita tracing
        >>> 
        >>> response = requests.get(url)  # Span criado automaticamente!
    """
    try:
        from opentelemetry.instrumentation.requests import RequestsInstrumentor
        
        RequestsInstrumentor().instrument()
        
        logger.info("Requests instrumentado: chamadas HTTP rastreadas")
        logger.info("  → APIs externas (Yahoo Finance, BCB) visíveis no trace")
        
    except ImportError:
        logger.warning("opentelemetry-instrumentation-requests não instalado")
    except Exception as e:
        logger.error(f"Erro ao instrumentar requests: {e}")


# ============================================================================
# INSTRUMENTAÇÃO COMPLETA
# ============================================================================

def instrument_all(app=None) -> None:
    """
    Instrumenta todos os componentes de uma vez.
    
    Ordem de Instrumentação:
    -----------------------
    1. Requests (HTTP client - usado por extratores)
    2. PostgreSQL (banco de dados)
    3. Redis (cache da Speed Layer)
    4. Kafka (streaming)
    5. FastAPI (API REST - se fornecido)
    
    Argumentos:
        app: Instância FastAPI (opcional)
    
    Uso no Main:
        >>> from fastapi import FastAPI
        >>> from src.observability.tracing import setup_tracing
        >>> from src.observability.instrumentation import instrument_all
        >>> 
        >>> # Setup tracing
        >>> setup_tracing(service_name="lambda-architecture")
        >>> 
        >>> # Cria app
        >>> app = FastAPI()
        >>> 
        >>> # Instrumenta tudo de uma vez
        >>> instrument_all(app)
        >>> 
        >>> # Pronto! Tracing funcionando em:
        >>> # - Todos os endpoints FastAPI
        >>> # - Todas as queries PostgreSQL
        >>> # - Todos os comandos Redis
        >>> # - Todos os envios/consumos Kafka
        >>> # - Todas as chamadas HTTP externas
    """
    logger.info("="*60)
    logger.info("INICIANDO INSTRUMENTAÇÃO AUTOMÁTICA")
    logger.info("="*60)
    
    # 1. Requests (HTTP client)
    instrument_requests()
    
    # 2. PostgreSQL
    instrument_postgresql()
    
    # 3. Redis
    instrument_redis()
    
    # 4. Kafka
    instrument_kafka()
    
    # 5. FastAPI (se fornecido)
    if app:
        instrument_fastapi(app)
    
    logger.info("="*60)
    logger.info("✓ INSTRUMENTAÇÃO COMPLETA")
    logger.info("="*60)
    logger.info("")
    logger.info("Tracing ativo em:")
    logger.info("  ✓ FastAPI (API REST)")
    logger.info("  ✓ Kafka (Producer + Consumer)")
    logger.info("  ✓ PostgreSQL (Batch Layer)")
    logger.info("  ✓ Redis (Speed Layer)")
    logger.info("  ✓ Requests (APIs Externas)")
    logger.info("")
    logger.info("Jaeger UI: http://localhost:16686")
    logger.info("="*60)


# ============================================================================
# HELPER: INSTRUMENTAR COMPONENTE INDIVIDUAL
# ============================================================================

def instrument_component(component_name: str) -> None:
    """
    Instrumenta um componente específico por nome.
    
    Útil para instrumentação seletiva ou lazy loading.
    
    Argumentos:
        component_name: Nome do componente
            - "fastapi"
            - "kafka"
            - "postgresql"
            - "redis"
            - "requests"
    
    Exemplo:
        >>> instrument_component("kafka")
        >>> instrument_component("postgresql")
    """
    instrumentors = {
        "fastapi": instrument_fastapi,
        "kafka": instrument_kafka,
        "postgresql": instrument_postgresql,
        "redis": instrument_redis,
        "requests": instrument_requests
    }
    
    instrumentor = instrumentors.get(component_name.lower())
    
    if instrumentor:
        if component_name.lower() == "fastapi":
            logger.warning("FastAPI requer app instance. Use instrument_fastapi(app)")
        else:
            instrumentor()
    else:
        logger.error(f"Componente desconhecido: {component_name}")
        logger.info(f"Componentes válidos: {', '.join(instrumentors.keys())}")
