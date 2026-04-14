"""
Retry and Circuit Breaker Patterns

Implements resilience patterns for distributed systems:
- Exponential backoff retry
- Circuit breaker to prevent cascade failures
- Timeout handling
- Fallback strategies

These patterns are essential for production ML/data pipelines
that depend on external services (Kafka, MinIO, APIs).
"""

import time
import functools
from typing import Callable, Type, Tuple, Optional
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class CircuitState(Enum):
    """
    Circuit breaker states:
    - CLOSED: Normal operation, requests pass through
    - OPEN: Failures threshold exceeded, requests fail fast
    - HALF_OPEN: Testing if service recovered, limited requests allowed
    """
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


def retry_with_backoff(
    max_attempts: int = 3,
    initial_delay: float = 1.0,
    exponential_base: float = 2.0,
    max_delay: float = 60.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
    fallback: Optional[Callable] = None
):
    """
    Decorator that retries a function with exponential backoff.
    
    Pattern explanation:
    When external services (Kafka, S3) have transient failures,
    immediate retries can overwhelm them. Exponential backoff
    gives services time to recover while still attempting reconnection.
    
    Args:
        max_attempts: Total attempts (1 initial + retries)
        initial_delay: First retry delay in seconds
        exponential_base: Multiplier for each retry (2 = double each time)
        max_delay: Cap on retry delay (prevents infinite waits)
        exceptions: Tuple of exception types to retry on
        fallback: Function to call if all retries fail
    
    Example:
        @retry_with_backoff(max_attempts=5, exceptions=(ConnectionError,))
        def connect_to_kafka():
            return KafkaConsumer(...)
    
    With exponential_base=2, delays are: 1s, 2s, 4s, 8s, 16s...
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                
                except exceptions as e:
                    last_exception = e
                    
                    if attempt == max_attempts:
                        logger.error(
                            f"{func.__name__} failed after {max_attempts} attempts",
                            exc_info=True
                        )
                        # Chama fallback se fornecido
                        if fallback:
                            logger.info(f"Calling fallback for {func.__name__}")
                            return fallback(*args, **kwargs)
                        raise
                    
                    # Calcula atraso com backoff exponencial
                    delay = min(
                        initial_delay * (exponential_base ** (attempt - 1)),
                        max_delay
                    )
                    
                    logger.warning(
                        f"{func.__name__} failed (attempt {attempt}/{max_attempts}). "
                        f"Retrying in {delay:.1f}s... Error: {str(e)}"
                    )
                    time.sleep(delay)
            
            # Nunca deveria chegar aqui, mas é uma rede de segurança
            if last_exception:
                raise last_exception
        
        return wrapper
    return decorator


class CircuitBreaker:
    """
    Prevents cascade failures in distributed systems.
    
    How it works:
    1. CLOSED state: Requests pass through normally
    2. If failure_threshold failures occur within time_window,
       circuit opens
    3. OPEN state: All requests fail immediately (fast-fail)
    4. After recovery_timeout, circuit goes to HALF_OPEN
    5. HALF_OPEN: Next request tests if service recovered
       - Success → CLOSED
       - Failure → OPEN again
    
    Why this matters:
    If Kafka is down, we don't want to wait 30s per request
    for timeout. Circuit breaker fails fast, saving time
    and preventing resource exhaustion.
    
    Usage:
        kafka_breaker = CircuitBreaker(failure_threshold=5, time_window=60)
        
        @kafka_breaker
        def consume_kafka():
            return consumer.poll()
    """
    
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        time_window: float = 120.0
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.time_window = time_window
        
        self.failure_count = 0
        self.last_failure_time = None
        self.last_attempt_time = None
        self.state = CircuitState.CLOSED
    
    def __call__(self, func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Verifica se o circuito deve transicionar de estado
            self._check_state_transition()
            
            if self.state == CircuitState.OPEN:
                # Falha rápido sem chamar a função
                raise Exception(
                    f"Circuit breaker OPEN for {func.__name__}. "
                    f"Service unavailable. Retry after {self.recovery_timeout}s"
                )
            
            try:
                result = func(*args, **kwargs)
                self._on_success()
                return result
            
            except Exception as e:
                self._on_failure()
                raise
        
        return wrapper
    
    def _check_state_transition(self):
        """Verifica se o circuito deve mudar de estado baseado no tempo e falhas."""
        now = time.time()
        
        if self.state == CircuitState.OPEN:
            # Verifica se o timeout de recuperação passou
            if self.last_failure_time and (now - self.last_failure_time) >= self.recovery_timeout:
                logger.info("Circuit breaker transitioning to HALF_OPEN (testing recovery)")
                self.state = CircuitState.HALF_OPEN
                self.failure_count = 0
        
        elif self.state == CircuitState.CLOSED:
            # Reseta contador de falhas se a janela de tempo passou
            if self.last_failure_time and (now - self.last_failure_time) > self.time_window:
                self.failure_count = 0
    
    def _on_success(self):
        """Trata execução bem-sucedida da função."""
        if self.state == CircuitState.HALF_OPEN:
            logger.info("Circuit breaker HALF_OPEN → CLOSED (service recovered)")
            self.state = CircuitState.CLOSED
            self.failure_count = 0
    
    def _on_failure(self):
        """Trata execução falhada da função."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.state == CircuitState.HALF_OPEN:
            # Falha única em HALF_OPEN reabre o circuito
            logger.warning("Circuit breaker HALF_OPEN → OPEN (service still down)")
            self.state = CircuitState.OPEN
        
        elif self.failure_count >= self.failure_threshold:
            logger.error(
                f"Circuit breaker opening after {self.failure_count} failures "
                f"in {self.time_window}s window"
            )
            self.state = CircuitState.OPEN


def timeout(seconds: float):
    """
    Decorator to enforce function timeout.
    
    Critical for preventing hanging operations in data pipelines.
    If Kafka read hangs, we want to fail fast rather than
    block entire pipeline.
    
    Note: Uses signal module (Unix) or threading (Windows).
    For production, consider using asyncio with asyncio.wait_for()
    
    Args:
        seconds: Maximum execution time
    
    Example:
        @timeout(30.0)
        def fetch_from_api():
            return requests.get(url, timeout=30)
    """
    import signal
    import platform
    
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Sistemas baseados em Unix podem usar signals
            if platform.system() != 'Windows':
                def timeout_handler(signum, frame):
                    raise TimeoutError(f"{func.__name__} exceeded {seconds}s timeout")
                
                old_handler = signal.signal(signal.SIGALRM, timeout_handler)
                signal.alarm(int(seconds))
                
                try:
                    result = func(*args, **kwargs)
                finally:
                    signal.alarm(0)
                    signal.signal(signal.SIGALRM, old_handler)
                
                return result
            
            else:
                # Windows: usa threading (menos confiável mas funciona)
                import threading
                
                result = [None]
                exception = [None]
                
                def target():
                    try:
                        result[0] = func(*args, **kwargs)
                    except Exception as e:
                        exception[0] = e
                
                thread = threading.Thread(target=target)
                thread.daemon = True
                thread.start()
                thread.join(timeout=seconds)
                
                if thread.is_alive():
                    logger.error(f"{func.__name__} timed out after {seconds}s")
                    raise TimeoutError(f"{func.__name__} exceeded {seconds}s timeout")
                
                if exception[0]:
                    raise exception[0]
                
                return result[0]
        
        return wrapper
    return decorator
