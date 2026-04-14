"""
Performance Profiling Utilities

Tracks pipeline performance metrics:
- Memory usage (peak, current)
- CPU usage
- Execution time per stage
- Throughput (records/second, MB/second)
- Bottleneck identification

Usage:
    profiler = PerformanceProfiler()
    
    with profiler.stage("bronze_processing"):
        # ... processing code
        profiler.record_throughput(records=10000, bytes=1000000)
    
    report = profiler.generate_report()
    logger.info("Performance report", extra={'report': report})
"""

import time
import psutil
import os
from contextlib import contextmanager
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
import threading

from src.utils import get_logger

logger = get_logger(__name__)

from src.utils import get_logger

logger = get_logger(__name__)


@dataclass
class StageMetrics:
    """Métricas para um único estágio do pipeline"""
    name: str
    start_time: float
    end_time: Optional[float] = None
    duration_seconds: Optional[float] = None
    
    # Uso de recursos
    memory_start_mb: float = 0.0
    memory_peak_mb: float = 0.0
    memory_end_mb: float = 0.0
    cpu_percent_avg: float = 0.0
    
    # Throughput
    records_processed: int = 0
    bytes_processed: int = 0
    throughput_records_per_sec: float = 0.0
    throughput_mb_per_sec: float = 0.0
    
    def finalize(self):
        """Calcula métricas derivadas após completar o estágio"""
        if self.end_time:
            self.duration_seconds = self.end_time - self.start_time
            
            if self.duration_seconds > 0:
                self.throughput_records_per_sec = self.records_processed / self.duration_seconds
                self.throughput_mb_per_sec = (self.bytes_processed / 1024 / 1024) / self.duration_seconds
    
    def to_dict(self) -> Dict:
        """Converte para dict para serialização JSON"""
        return {
            'name': self.name,
            'duration_seconds': round(self.duration_seconds, 2) if self.duration_seconds else None,
            'memory_peak_mb': round(self.memory_peak_mb, 2),
            'cpu_percent_avg': round(self.cpu_percent_avg, 2),
            'records_processed': self.records_processed,
            'bytes_processed': self.bytes_processed,
            'throughput_records_per_sec': round(self.throughput_records_per_sec, 2),
            'throughput_mb_per_sec': round(self.throughput_mb_per_sec, 2)
        }


class PerformanceProfiler:
    """
    Tracks and analyzes pipeline performance.
    
    Best practices:
    - Use context managers for automatic timing
    - Monitor memory to prevent OOM (Out Of Memory)
    - Track throughput to identify bottlenecks
    - Generate reports for optimization decisions
    
    Example output:
    {
        "total_duration": 45.3,
        "stages": {
            "bronze": {"duration": 12.5, "throughput": 4800 rec/s},
            "silver": {"duration": 18.2, "throughput": 3300 rec/s},
            "gold": {"duration": 5.1, "throughput": 980 rec/s}
        },
        "bottleneck": "silver"  # Estágio mais lento
    }
    """
    
    def __init__(self):
        self.stages: List[StageMetrics] = []
        self.current_stage: Optional[StageMetrics] = None
        self.start_time = time.time()
        self.process = psutil.Process(os.getpid())
        self._monitoring = False
        self._monitor_thread = None
    
    @contextmanager
    def stage(self, name: str):
        """
        Context manager for timing a pipeline stage.
        
        Usage:
            with profiler.stage("bronze_processing"):
                df = process_bronze(messages)
        """
        # Inicia estágio
        stage_metrics = StageMetrics(
            name=name,
            start_time=time.time(),
            memory_start_mb=self._get_memory_mb()
        )
        
        self.current_stage = stage_metrics
        
        # Inicia monitoramento de memória em thread
        self._start_monitoring(stage_metrics)
        
        logger.debug(f"Starting stage: {name}")
        
        try:
            yield stage_metrics
        finally:
            # Finaliza estágio
            stage_metrics.end_time = time.time()
            stage_metrics.memory_end_mb = self._get_memory_mb()
            stage_metrics.finalize()
            
            self._stop_monitoring()
            
            self.stages.append(stage_metrics)
            self.current_stage = None
            
            logger.info(
                f"Completed stage: {name}",
                extra={'extra_data': stage_metrics.to_dict()}
            )
    
    def record_throughput(self, records: int = 0, bytes: int = 0):
        """
        Record throughput for current stage.
        
        Call this inside a stage context to track processing volume.
        
        Args:
            records: Number of records processed
            bytes: Number of bytes processed
        """
        if self.current_stage:
            self.current_stage.records_processed = records
            self.current_stage.bytes_processed = bytes
    
    def generate_report(self) -> Dict:
        """
        Gera relatorio de performance com metricas detalhadas.
        
        Returns:
            Dict com metricas totais, breakdown por etapa e analise de gargalos
        """
        total_duration = time.time() - self.start_time
        
        stages_dict = {stage.name: stage.to_dict() for stage in self.stages}
        
        # Identifica gargalo (estágio mais lento)
        bottleneck = None
        if self.stages:
            slowest = max(self.stages, key=lambda s: s.duration_seconds or 0)
            bottleneck = {
                'stage': slowest.name,
                'duration_seconds': round(slowest.duration_seconds, 2) if slowest.duration_seconds else 0,
                'percent_of_total': round((slowest.duration_seconds or 0) / total_duration * 100, 2)
            }
        
        # Calcula throughput total
        total_records = sum(s.records_processed for s in self.stages)
        total_bytes = sum(s.bytes_processed for s in self.stages)
        
        overall_throughput = {
            'records_per_sec': round(total_records / total_duration, 2) if total_duration > 0 else 0,
            'mb_per_sec': round((total_bytes / 1024 / 1024) / total_duration, 2) if total_duration > 0 else 0
        }
        
        # Estatísticas de memória
        memory_stats = {
            'peak_mb': round(max(s.memory_peak_mb for s in self.stages), 2) if self.stages else 0,
            'current_mb': round(self._get_memory_mb(), 2)
        }
        
        return {
            'total_duration_seconds': round(total_duration, 2),
            'stages': stages_dict,
            'bottleneck': bottleneck,
            'overall_throughput': overall_throughput,
            'memory_stats': memory_stats,
            'timestamp': datetime.utcnow().isoformat()
        }
    
    def print_report(self):
        """
        Imprime relatório de performance formatado usando logger.
        
        Usa logger.info() ao invés de print() para permitir:
        - Redirecionamento para arquivo
        - Integração com sistemas de logging
        - Desabilitar em testes
        - Formato estruturado (JSON) quando necessário
        """
        report = self.generate_report()
        
        separator = "=" * 70
        
        # Criar linhas do relatório
        report_lines = [
            "",
            separator,
            "  PERFORMANCE REPORT",
            separator,
            f"\nTotal Duration: {report['total_duration_seconds']}s",
            f"Memory Peak: {report['memory_stats']['peak_mb']} MB",
            f"Overall Throughput: {report['overall_throughput']['records_per_sec']} rec/s",
            "\nStage Breakdown:"
        ]
        
        # Adicionar breakdown por estágio
        for stage_name, metrics in report['stages'].items():
            report_lines.extend([
                f"  {stage_name}:",
                f"    Duration: {metrics['duration_seconds']}s",
                f"    Throughput: {metrics['throughput_records_per_sec']} rec/s",
                f"    Memory Peak: {metrics['memory_peak_mb']} MB"
            ])
        
        # Adicionar bottleneck se existir
        if report['bottleneck']:
            report_lines.extend([
                f"\n[AVISO]  Bottleneck: {report['bottleneck']['stage']}",
                f"   ({report['bottleneck']['percent_of_total']}% of total time)"
            ])
        
        report_lines.append(separator + "\n")
        
        # Log cada linha (permite melhor controle de output)
        for line in report_lines:
            logger.info(line)
    
    # ========================================
    # MÉTODOS PRIVADOS
    # ========================================
    
    def _get_memory_mb(self) -> float:
        """Obtém uso de memória atual em MB"""
        try:
            return self.process.memory_info().rss / 1024 / 1024
        except Exception:
            return 0.0
    
    def _get_cpu_percent(self) -> float:
        """Obtém percentual de uso de CPU atual"""
        try:
            return self.process.cpu_percent(interval=0.1)
        except Exception:
            return 0.0
    
    def _start_monitoring(self, stage: StageMetrics):
        """Start background thread to monitor memory/CPU"""
        self._monitoring = True
        
        def monitor():
            cpu_samples = []
            peak_memory = stage.memory_start_mb
            
            while self._monitoring:
                memory = self._get_memory_mb()
                cpu = self._get_cpu_percent()
                
                peak_memory = max(peak_memory, memory)
                cpu_samples.append(cpu)
                
                time.sleep(0.5)  # Sample every 500ms
            
            # Update stage metrics
            stage.memory_peak_mb = peak_memory
            stage.cpu_percent_avg = sum(cpu_samples) / len(cpu_samples) if cpu_samples else 0
        
        self._monitor_thread = threading.Thread(target=monitor, daemon=True)
        self._monitor_thread.start()
    
    def _stop_monitoring(self):
        """Stop background monitoring thread"""
        self._monitoring = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=2.0)


# Decorator for individual function profiling
def profile_function(profiler: Optional[PerformanceProfiler] = None):
    """
    Decorator to profile individual functions.
    
    Usage:
        @profile_function(profiler)
        def process_data(df):
            # ... processing
            return result
    """
    import functools
    
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if profiler:
                with profiler.stage(func.__name__):
                    return func(*args, **kwargs)
            else:
                # No profiler, just execute
                return func(*args, **kwargs)
        return wrapper
    return decorator
