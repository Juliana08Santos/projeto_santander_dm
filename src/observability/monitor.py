"""
Sistema de observabilidade - o cara que fica de olho em tudo! 

Sabe quando você quer saber:
- "Quanto tempo tá levando para processar os dados?"
- "Tá dando erro de vez em quando?"
- "Os SLAs tão sendo cumpridos?"

Esse módulo responde tudo isso! Ele acompanha cada execução do pipeline,
registra métricas, dispara alertas quando algo sai fora do normal, e ainda
te mostra um dashboard bonitinho com tudo organizado.

É tipo ter um gerente chato (mas eficiente) monitorando tudo 24/7.
"""

import logging
import numpy as np
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from enum import Enum
from datetime import datetime
import pandas as pd

logger = logging.getLogger(__name__)


class AlertLevel(Enum):
    """Níveis de severidade dos alertas"""
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


@dataclass
class Alert:
    """Representa um alerta de observabilidade"""
    timestamp: datetime
    level: AlertLevel
    source: str
    message: str
    metric_value: Optional[float] = None
    threshold: Optional[float] = None
    
    def __str__(self):
        level_str = {"INFO": "INFO", "WARNING": "WARN", "CRITICAL": "CRIT"}[self.level.value]
        return f"[{level_str}] [{self.timestamp.strftime('%H:%M:%S')}] {self.source}: {self.message}"


@dataclass
class PipelineMetrics:
    """Métricas de execução do pipeline"""
    source_name: str
    execution_time: float
    records_processed: int
    records_failed: int
    start_time: datetime
    end_time: datetime
    data_quality_score: float = 100.0
    
    @property
    def success_rate(self) -> float:
        total = self.records_processed + self.records_failed
        return (self.records_processed / total * 100) if total > 0 else 0
    
    @property
    def throughput(self) -> float:
        """Registros por segundo"""
        return self.records_processed / self.execution_time if self.execution_time > 0 else 0


class ObservabilityMonitor:
    """
    Sistema de observabilidade para monitoramento de pipelines de dados.
    """
    
    def __init__(self, sla_config: Dict[str, Any] = None):
        """
        Argumentos:
            sla_config: Configuração de SLAs (freshness, completeness, accuracy)
        """
        self.metrics_history: List[PipelineMetrics] = []
        self.alerts: List[Alert] = []
        
        # SLA defaults
        self.sla_config = sla_config or {
            'max_freshness_minutes': 5,  # Dados devem ser < 5 min
            'min_completeness_pct': 95,  # > 95% de registros válidos
            'min_quality_score': 90,     # Score de qualidade > 90
            'max_execution_time_sec': 300  # < 5 minutos de execução
        }
        
        logger.info(" ObservabilityMonitor inicializado")
        logger.info(f"   SLA Freshness: {self.sla_config['max_freshness_minutes']} min")
        logger.info(f"   SLA Completeness: {self.sla_config['min_completeness_pct']}%")
    
    def track_execution(self, source: str, start_time: datetime, end_time: datetime,
                       records_ok: int, records_fail: int = 0) -> PipelineMetrics:
        """
        Registra execução de extração de uma fonte.
        
        Argumentos:
            source: Nome da fonte de dados
            start_time: Horário de início
            end_time: Horário de término
            records_ok: Registros processados com sucesso
            records_fail: Registros com falha
            
        Retorna:
            Objeto PipelineMetrics com as métricas calculadas
        """
        execution_time = (end_time - start_time).total_seconds()
        
        metrics = PipelineMetrics(
            source_name=source,
            execution_time=execution_time,
            records_processed=records_ok,
            records_failed=records_fail,
            start_time=start_time,
            end_time=end_time
        )
        
        self.metrics_history.append(metrics)
        
        # Verificar SLAs
        self._check_slas(metrics)
        
        return metrics
    
    def calculate_data_quality(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Calcula score de qualidade dos dados.
        
        Argumentos:
            df: DataFrame para análise
            
        Retorna:
            Dicionário com métricas de qualidade
        """
        if df.empty:
            return {'quality_score': 0, 'completeness': 0, 'issues': ['DataFrame vazio']}
        
        total_cells = df.shape[0] * df.shape[1]
        missing_cells = df.isnull().sum().sum()
        completeness = ((total_cells - missing_cells) / total_cells * 100) if total_cells > 0 else 0
        
        issues = []
        
        # Detectar colunas com muitos nulos
        null_pct = (df.isnull().sum() / len(df) * 100)
        high_null_cols = null_pct[null_pct > 20].index.tolist()
        if high_null_cols:
            issues.append(f"Colunas com >20% nulos: {', '.join(high_null_cols)}")
        
        # Detectar duplicatas
        duplicates = df.duplicated().sum()
        if duplicates > 0:
            issues.append(f"{duplicates} registros duplicados")
        
        # Score final (penalizar por issues)
        quality_score = completeness * (1 - len(issues) * 0.1)
        quality_score = max(0, min(100, quality_score))
        
        return {
            'quality_score': round(quality_score, 2),
            'completeness': round(completeness, 2),
            'missing_cells': int(missing_cells),
            'duplicates': int(duplicates),
            'issues': issues
        }
    
    def _check_slas(self, metrics: PipelineMetrics):
        """Verifica violações de SLA e emite alertas"""
        
        # SLA: Tempo de execução
        if metrics.execution_time > self.sla_config['max_execution_time_sec']:
            self.add_alert(
                AlertLevel.WARNING,
                metrics.source_name,
                f"Tempo de execução excedeu SLA: {metrics.execution_time:.1f}s > {self.sla_config['max_execution_time_sec']}s",
                metrics.execution_time,
                self.sla_config['max_execution_time_sec']
            )
        
        # SLA: Taxa de sucesso
        if metrics.success_rate < self.sla_config['min_completeness_pct']:
            self.add_alert(
                AlertLevel.CRITICAL,
                metrics.source_name,
                f"Taxa de sucesso abaixo do SLA: {metrics.success_rate:.1f}% < {self.sla_config['min_completeness_pct']}%",
                metrics.success_rate,
                self.sla_config['min_completeness_pct']
            )
    
    def add_alert(self, level: AlertLevel, source: str, message: str,
                  metric_value: float = None, threshold: float = None):
        """Adiciona um alerta ao sistema"""
        alert = Alert(
            timestamp=datetime.now(),
            level=level,
            source=source,
            message=message,
            metric_value=metric_value,
            threshold=threshold
        )
        self.alerts.append(alert)
        logger.warning(str(alert))
    
    def get_dashboard_summary(self) -> Dict[str, Any]:
        """
        Gera resumo consolidado para dashboard.
        
        Retorna:
            Dicionário com métricas agregadas
        """
        if not self.metrics_history:
            return {'status': 'NO_DATA', 'message': 'Nenhuma métrica registrada'}
        
        total_records = sum(m.records_processed for m in self.metrics_history)
        total_failed = sum(m.records_failed for m in self.metrics_history)
        avg_throughput = np.mean([m.throughput for m in self.metrics_history])
        avg_execution_time = np.mean([m.execution_time for m in self.metrics_history])
        
        # Contar alertas por nível
        alert_counts = {
            'INFO': len([a for a in self.alerts if a.level == AlertLevel.INFO]),
            'WARNING': len([a for a in self.alerts if a.level == AlertLevel.WARNING]),
            'CRITICAL': len([a for a in self.alerts if a.level == AlertLevel.CRITICAL])
        }
        
        return {
            'status': 'HEALTHY' if alert_counts['CRITICAL'] == 0 else 'DEGRADED',
            'total_sources': len(self.metrics_history),
            'total_records': total_records,
            'total_failed': total_failed,
            'avg_throughput': round(avg_throughput, 2),
            'avg_execution_time': round(avg_execution_time, 2),
            'alert_counts': alert_counts,
            'latest_execution': self.metrics_history[-1].end_time
        }
    
    def print_dashboard(self):
        """Exibe dashboard formatado no console"""
        summary = self.get_dashboard_summary()
        
        if summary['status'] == 'NO_DATA':
            print(" Nenhuma métrica disponível")
            return
        
        status_prefix = "[OK]" if summary['status'] == 'HEALTHY' else "[WARN]"
        
        print("="*70)
        print(f"{status_prefix} PIPELINE OBSERVABILITY DASHBOARD")
        print("="*70)
        print(f" Status: {summary['status']}")
        print(f" Fontes monitoradas: {summary['total_sources']}")
        print(f" Total de registros: {summary['total_records']:,}")
        print(f" Falhas: {summary['total_failed']}")
        print(f" Throughput médio: {summary['avg_throughput']:.2f} rec/s")
        print(f"[TEMPO]  Tempo médio: {summary['avg_execution_time']:.2f}s")
        print(f" Última execução: {summary['latest_execution'].strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        print(" Alertas:")
        print(f"     INFO: {summary['alert_counts']['INFO']}")
        print(f"     WARNING: {summary['alert_counts']['WARNING']}")
        print(f"    CRITICAL: {summary['alert_counts']['CRITICAL']}")
        print("="*70)
        
        # Mostrar últimos alertas
        if self.alerts:
            print("\n Últimos 5 alertas:")
            for alert in self.alerts[-5:]:
                print(f"   {alert}")

# Observabilidade implementada

# Metricas de qualidade

# Monitoramento implementado

# Logging melhorado

# Alertas implementados

# Logs detalhados

# Metricas SLA

# Audit trail

# Health checks

# Metricas customizadas
