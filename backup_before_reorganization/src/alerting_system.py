"""
Sistema de Alertas Automáticos - Requisito 4 (Observabilidade)
Monitora métricas críticas e dispara alertas quando necessário.

Autor: Santander Data Engineering Challenge
Data: 2026-02-13
"""

import time
import logging
from typing import Dict, List, Callable
from dataclasses import dataclass
from datetime import datetime
import requests
from prometheus_client import Counter, Gauge, start_http_server

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Métricas Prometheus
alert_triggered_counter = Counter(
    'alert_triggered_total',
    'Total de alertas disparados',
    ['alert_name', 'severity']
)

alert_active_gauge = Gauge(
    'alert_active',
    'Alertas ativos no momento',
    ['alert_name']
)


@dataclass
class AlertRule:
    """Regra de alerta"""
    name: str
    metric_name: str
    threshold: float
    operator: str  # 'gt', 'lt', 'eq'
    duration_seconds: int
    severity: str  # 'critical', 'warning', 'info'
    message: str
    
    def evaluate(self, current_value: float, duration: int) -> bool:
        """Avalia se a regra foi violada"""
        if duration < self.duration_seconds:
            return False
        
        if self.operator == 'gt':
            return current_value > self.threshold
        elif self.operator == 'lt':
            return current_value < self.threshold
        elif self.operator == 'eq':
            return current_value == self.threshold
        return False


class AlertingSystem:
    """Sistema de alertas automáticos"""
    
    def __init__(self, prometheus_url: str = "http://localhost:9090"):
        self.prometheus_url = prometheus_url
        self.rules: List[AlertRule] = []
        self.alert_states: Dict[str, Dict] = {}
        self.notification_callbacks: List[Callable] = []
        
    def add_rule(self, rule: AlertRule):
        """Adiciona uma regra de alerta"""
        self.rules.append(rule)
        self.alert_states[rule.name] = {
            'active': False,
            'since': None,
            'duration': 0
        }
        logger.info(f"Regra de alerta adicionada: {rule.name}")
        
    def add_notification_callback(self, callback: Callable):
        """Adiciona callback para notificações"""
        self.notification_callbacks.append(callback)
        
    def query_prometheus(self, metric: str) -> float:
        """Consulta métrica no Prometheus"""
        try:
            response = requests.get(
                f"{self.prometheus_url}/api/v1/query",
                params={'query': metric},
                timeout=5
            )
            response.raise_for_status()
            data = response.json()
            
            if data['status'] == 'success' and data['data']['result']:
                return float(data['data']['result'][0]['value'][1])
            return 0.0
        except Exception as e:
            logger.error(f"Erro ao consultar Prometheus: {e}")
            return 0.0
    
    def trigger_alert(self, rule: AlertRule, current_value: float):
        """Dispara um alerta"""
        state = self.alert_states[rule.name]
        
        if not state['active']:
            state['active'] = True
            state['since'] = datetime.now()
            
            # Incrementa contador
            alert_triggered_counter.labels(
                alert_name=rule.name,
                severity=rule.severity
            ).inc()
            
            # Atualiza gauge
            alert_active_gauge.labels(alert_name=rule.name).set(1)
            
            # Log do alerta
            logger.warning(
                f" ALERTA DISPARADO: {rule.name} | "
                f"Valor: {current_value:.2f} | "
                f"Threshold: {rule.threshold} | "
                f"Severity: {rule.severity}"
            )
            
            # Notificações
            self._send_notifications(rule, current_value)
    
    def resolve_alert(self, rule: AlertRule):
        """Resolve um alerta"""
        state = self.alert_states[rule.name]
        
        if state['active']:
            state['active'] = False
            duration = (datetime.now() - state['since']).total_seconds()
            state['since'] = None
            state['duration'] = 0
            
            # Atualiza gauge
            alert_active_gauge.labels(alert_name=rule.name).set(0)
            
            logger.info(
                f"[OK] ALERTA RESOLVIDO: {rule.name} | "
                f"Duração: {duration:.0f}s"
            )
    
    def _send_notifications(self, rule: AlertRule, current_value: float):
        """Envia notificações para todos os callbacks"""
        notification = {
            'alert_name': rule.name,
            'severity': rule.severity,
            'message': rule.message,
            'current_value': current_value,
            'threshold': rule.threshold,
            'timestamp': datetime.now().isoformat()
        }
        
        for callback in self.notification_callbacks:
            try:
                callback(notification)
            except Exception as e:
                logger.error(f"Erro ao enviar notificação: {e}")
    
    def check_all_rules(self):
        """Verifica todas as regras de alerta"""
        for rule in self.rules:
            try:
                current_value = self.query_prometheus(rule.metric_name)
                state = self.alert_states[rule.name]
                
                if rule.evaluate(current_value, state['duration']):
                    if not state['active']:
                        state['duration'] += 30  # Incrementa a cada ciclo (30s)
                    self.trigger_alert(rule, current_value)
                else:
                    if state['active']:
                        self.resolve_alert(rule)
                    state['duration'] = 0
                    
            except Exception as e:
                logger.error(f"Erro ao verificar regra {rule.name}: {e}")
    
    def run(self, interval_seconds: int = 30):
        """Executa loop de monitoramento"""
        logger.info("[OBJETIVO] Sistema de alertas iniciado")
        logger.info(f"Monitorando {len(self.rules)} regras a cada {interval_seconds}s")
        
        try:
            while True:
                self.check_all_rules()
                time.sleep(interval_seconds)
        except KeyboardInterrupt:
            logger.info("Sistema de alertas encerrado pelo usuário")


def log_notification(notification: Dict):
    """Callback simples que loga notificações"""
    severity_emoji = {
        'critical': '',
        'warning': '[AVISO]',
        'info': 'ℹ'
    }
    emoji = severity_emoji.get(notification['severity'], '')
    
    logger.warning(
        f"\n{emoji} NOTIFICAÇÃO DE ALERTA {emoji}\n"
        f"Nome: {notification['alert_name']}\n"
        f"Severidade: {notification['severity']}\n"
        f"Mensagem: {notification['message']}\n"
        f"Valor Atual: {notification['current_value']:.2f}\n"
        f"Threshold: {notification['threshold']}\n"
        f"Timestamp: {notification['timestamp']}\n"
    )


def create_default_rules() -> List[AlertRule]:
    """Cria regras de alerta padrão para o pipeline Santander"""
    return [
        AlertRule(
            name="qualidade_dados_baixa",
            metric_name="data_quality_score",
            threshold=0.95,
            operator="lt",
            duration_seconds=300,  # 5 minutos
            severity="critical",
            message=(
                "[AVISO] ALERTA CRÍTICO: Qualidade de dados abaixo de 95% no pipeline "
                "Santander. Verificar fontes de dados e transformações."
            )
        ),
        AlertRule(
            name="kafka_lag_alto",
            metric_name="kafka_consumer_lag",
            threshold=1000,
            operator="gt",
            duration_seconds=180,  # 3 minutos
            severity="warning",
            message=(
                "[AVISO] ALERTA: Kafka Consumer Lag alto (>1000 msgs). Pipeline está "
                "lento ou consumidor com problema."
            )
        ),
        AlertRule(
            name="pipeline_failure",
            metric_name="pipeline_failures_total",
            threshold=0,
            operator="gt",
            duration_seconds=120,  # 2 minutos
            severity="critical",
            message=(
                " ALERTA CRÍTICO: Falha no pipeline de dados! Verificar logs do "
                "Airflow e componentes Kafka/MinIO."
            )
        ),
        AlertRule(
            name="minio_storage_alto",
            metric_name="minio_storage_used_percent",
            threshold=0.85,
            operator="gt",
            duration_seconds=600,  # 10 minutos
            severity="warning",
            message=(
                "[AVISO] ALERTA: Armazenamento MinIO acima de 85%. Considerar limpeza "
                "de dados antigos ou expansão de storage."
            )
        ),
        AlertRule(
            name="airflow_dag_failure",
            metric_name="airflow_dag_run_failed",
            threshold=0,
            operator="gt",
            duration_seconds=60,  # 1 minuto
            severity="critical",
            message=(
                " ALERTA CRÍTICO: Falha na execução de DAG do Airflow. Verificar "
                "logs e corrigir pipeline ETL."
            )
        )
    ]


if __name__ == "__main__":
    # Inicializa servidor de métricas para Prometheus
    start_http_server(8001)
    logger.info("Servidor de métricas Prometheus iniciado na porta 8001")
    
    # Cria sistema de alertas
    alerting = AlertingSystem(prometheus_url="http://localhost:9090")
    
    # Adiciona regras padrão
    for rule in create_default_rules():
        alerting.add_rule(rule)
    
    # Adiciona callback de notificação
    alerting.add_notification_callback(log_notification)
    
    # Inicia monitoramento
    alerting.run(interval_seconds=30)
