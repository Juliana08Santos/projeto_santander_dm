"""
Monitoring Manager - Central Alert Management
==============================================

Integrates all alerting channels and SLA monitoring.

Author: Data Expert Pipeline
Date: 2026-02-14
"""

from datetime import datetime
from typing import Dict, List, Optional, Any
import logging

# Import alert channels and SLA monitor (refactored into separate files)
from .alert_channels import SlackAlerter, TeamsAlerter, EmailAlerter
from .sla_monitor import SLAMonitor

logger = logging.getLogger(__name__)


class MonitoringManager:
    """
    Gerenciador principal de monitoramento que integra todos os alerters.
    """

    def __init__(
        self,
        slack_webhook: Optional[str] = None,
        teams_webhook: Optional[str] = None,
        enable_email: bool = False,
    ):
        self.slack = SlackAlerter(slack_webhook)
        self.teams = TeamsAlerter(teams_webhook)
        self.email = EmailAlerter() if enable_email else None
        self.sla_monitor = SLAMonitor()

        # Estatísticas
        self.alerts_sent = 0
        self.last_alert_time = None

    def send_alert(
        self,
        message: str,
        level: str = "info",
        title: Optional[str] = None,
        fields: Optional[Dict[str, Any]] = None,
        channels: Optional[List[str]] = None,
    ):
        """
        Envia alerta para todos os canais configurados.
        
        Args:
            message: Mensagem do alerta
            level: info, warning, error, critical
            title: Título do alerta
            fields: Campos adicionais
            channels: Lista de canais (slack, teams, email). Se None, usa todos.
        """
        channels = channels or ["slack", "teams", "email"]

        if "slack" in channels and self.slack.enabled:
            self.slack.send_alert(message, level, title, fields)

        if "teams" in channels and self.teams.enabled:
            self.teams.send_alert(message, level,title, fields)

        if "email" in channels and self.email and self.email.enabled:
            self.email.send_alert(message, level, title, fields)

        self.alerts_sent += 1
        self.last_alert_time = datetime.now()

        logger.info(f"Alerta enviado ({level}): {title or message[:50]}")

    def monitor_pipeline_execution(
        self,
        pipeline_name: str,
        execution_time: float,
        rows_processed: int,
        success: bool,
        error_message: Optional[str] = None,
    ):
        """
        Monitora execução de pipeline e envia alertas se necessário.
        """
        # Verificar latência
        sla_ok, violation = self.sla_monitor.check_latency(pipeline_name, execution_time)
        if not sla_ok:
            self.send_alert(
                message=violation,
                level="warning",
                title=f"SLA Violation: {pipeline_name}",
                fields={
                    "Pipeline": pipeline_name,
                    "Execution Time": f"{execution_time:.1f}s",
                    "Rows Processed": f"{rows_processed:,}",
                },
            )

        # Verificar throughput
        if execution_time > 0:
            sla_ok, violation = self.sla_monitor.check_throughput(
                pipeline_name, rows_processed, execution_time
            )
            if not sla_ok:
                self.send_alert(
                    message=violation,
                    level="warning",
                    title=f"SLA Violation: {pipeline_name}",
                    fields={
                        "Pipeline": pipeline_name,
                        "Throughput": f"{rows_processed/execution_time:.0f} linhas/s",
                    },
                )

        # Alertar falha
        if not success:
            self.send_alert(
                message=error_message or "Pipeline execution failed",
                level="critical",
                title=f"Pipeline FAILED: {pipeline_name}",
                fields={
                    "Pipeline": pipeline_name,
                    "Execution Time": f"{execution_time:.1f}s",
                    "Rows Processed": f"{rows_processed:,}",
                    "Error": error_message or "Unknown error",
                },
            )

    def monitor_data_quality(
        self, layer: str, quality_score: float, failed_checks: List[str]
    ):
        """Monitora qualidade de dados e alerta se abaixo do SLA."""
        sla_ok, violation = self.sla_monitor.check_quality(
            f"{layer}_processing", quality_score
        )

        if not sla_ok:
            self.send_alert(
                message=f"{violation}\nChecks que falharam: {', '.join(failed_checks)}",
                level="error",
                title=f"Data Quality Issue: {layer.UPPER()}",
                fields={
                    "Layer": layer,
                    "Quality Score": f"{quality_score:.1%}",
                    "Failed Checks": len(failed_checks),
                },
            )

    def send_daily_summary(self):
        """Envia resumo diário de métricas."""
        violations = self.sla_monitor.get_recent_violations(hours=24)

        summary = f"""
**Resumo Diario do Pipeline**

- Alertas enviados: {self.alerts_sent}
- Violacoes de SLA: {len(violations)}
- Ultimo alerta: {self.last_alert_time.strftime('%H:%M:%S') if self.last_alert_time else 'N/A'}

Status: {'Todos os sistemas operacionais' if len(violations) == 0 else 'Problemas detectados'}
        """

        self.send_alert(
            message=summary.strip(), level="info", title="Daily Pipeline Summary"
        )


# Exemplo de uso
if __name__ == "__main__":
    print("Monitoring Alerts - Self Test")
    print("=" * 60)

    # Inicializar (sem webhooks reais para teste)
    monitor = MonitoringManager()

    print("\n1. Teste de SLA Monitor")
    print("-" * 60)

    # Simular violação de latência
    pipeline_name = "bronze_ingestion"
    execution_time = 400  # Excede SLA de 300s
    rows = 100000

    sla_ok, msg = monitor.sla_monitor.check_latency(pipeline_name, execution_time)
    print(f"Latency check: {'PASSOU' if sla_ok else 'VIOLOU'}")
    if msg:
        print(f"  {msg}")

    # Simular violação de throughput
    sla_ok, msg = monitor.sla_monitor.check_throughput(pipeline_name, rows, execution_time)
    print(f"Throughput check: {'PASSOU' if sla_ok else 'VIOLOU'}")
    if msg:
        print(f"  {msg}")

    print("\n2. Teste de Alertas (sem webhooks)")
    print("-" * 60)
    print(f"Slack configurado: {monitor.slack.enabled}")
    print(f"Teams configurado: {monitor.teams.enabled}")
    print(f"Email configurado: {monitor.email.enabled if monitor.email else False}")

    print("\n" + "=" * 60)
    print("Para ativar alertas, configure:")
    print("  export SLACK_WEBHOOK_URL='https://hooks.slack.com/services/...'")
    print("  export TEAMS_WEBHOOK_URL='https://outlook.office.com/webhook/...'")
    print("\nTestes concluidos! Sistema de monitoramento operacional.")
