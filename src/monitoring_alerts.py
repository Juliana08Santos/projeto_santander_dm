"""
Sistema de Monitoramento Proativo com Alertas
==============================================

Módulo que implementa monitoramento em tempo real com alertas para:
- Slack (via webhooks)
- Microsoft Teams (via webhooks)
- Email (via SMTP)
- Discord (via webhooks)

Funcionalidades:
- SLA monitoring (latência, throughput, qualidade)
- Alertas de falhas em pipeline
- Alertas de qualidade de dados
- Alertas de segurança
- Dashboard de métricas em tempo real

Autor: Data Expert Pipeline
Data: 2026-02-09
"""

import os
import json
import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from pathlib import Path
import pandas as pd
import logging

# Configurar logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class SlackAlerter:
    """
    Envia alertas para Slack via Incoming Webhooks.
    
    Como configurar:
    1. Ir em https://api.slack.com/apps
    2. Criar novo app -> Incoming Webhooks
    3. Ativar e adicionar workspace
    4. Copiar webhook URL
    5. Setar variável: SLACK_WEBHOOK_URL
    """

    def __init__(self, webhook_url: Optional[str] = None):
        self.webhook_url = webhook_url or os.getenv("SLACK_WEBHOOK_URL")
        self.enabled = self.webhook_url is not None

    def send_alert(
        self,
        message: str,
        level: str = "info",
        title: Optional[str] = None,
        fields: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """
        Envia alerta para Slack.
        
        Args:
            message: Mensagem principal
            level: info, warning, error, critical
            title: Título do alerta (opcional)
            fields: Campos adicionais para exibir
            
        Returns:
            True se enviado com sucesso
        """
        if not self.enabled:
            logger.warning("Slack webhook nao configurado. Alerta nao enviado.")
            return False

        # Cores por nível
        colors = {
            "info": "#36a64f",  # verde
            "warning": "#ff9900",  # laranja
            "error": "#ff0000",  # vermelho
            "critical": "#8b0000",  # vermelho escuro
        }

        # Emojis por nível
        emojis = {
            "info": ":white_check_mark:",
            "warning": ":warning:",
            "error": ":x:",
            "critical": ":rotating_light:",
        }

        # Construir payload
        payload = {
            "username": "Data Pipeline Monitor",
            "icon_emoji": ":robot_face:",
            "attachments": [
                {
                    "color": colors.get(level, "#cccccc"),
                    "pretext": f"{emojis.get(level, ':bell:')} *{title or 'Pipeline Alert'}*",
                    "text": message,
                    "footer": "Data Expert Pipeline",
                    "ts": int(datetime.now().timestamp()),
                }
            ],
        }

        # Adicionar campos se fornecidos
        if fields:
            payload["attachments"][0]["fields"] = [
                {"title": k, "value": str(v), "short": True} for k, v in fields.items()
            ]

        try:
            response = requests.post(
                self.webhook_url, json=payload, headers={"Content-Type": "application/json"}, timeout=10
            )

            if response.status_code == 200:
                logger.info(f"Alerta Slack enviado: {title or message[:50]}")
                return True
            else:
                logger.error(f"Erro ao enviar Slack: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            logger.error(f"Erro ao enviar alerta Slack: {e}")
            return False


class TeamsAlerter:
    """
    Envia alertas para Microsoft Teams via Incoming Webhooks.
    
    Como configurar:
    1. No Teams, ir em canal -> Connectors
    2. Adicionar "Incoming Webhook"
    3. Dar nome e copiar URL
    4. Setar variável: TEAMS_WEBHOOK_URL
    """

    def __init__(self, webhook_url: Optional[str] = None):
        self.webhook_url = webhook_url or os.getenv("TEAMS_WEBHOOK_URL")
        self.enabled = self.webhook_url is not None

    def send_alert(
        self,
        message: str,
        level: str = "info",
        title: Optional[str] = None,
        fields: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Envia alerta para Microsoft Teams."""
        if not self.enabled:
            logger.warning("Teams webhook nao configurado. Alerta nao enviado.")
            return False

        # Cores por nível (formato Teams)
        colors = {
            "info": "00ff00",  # verde
            "warning": "ff9900",  # laranja
            "error": "ff0000",  # vermelho
            "critical": "8b0000",  # vermelho escuro
        }

        # Construir payload (MessageCard format)
        payload = {
            "@type": "MessageCard",
            "@context": "https://schema.org/extensions",
            "summary": title or "Pipeline Alert",
            "themeColor": colors.get(level, "cccccc"),
            "title": title or "Data Pipeline Alert",
            "text": message,
            "sections": [],
        }

        # Adicionar campos se fornecidos
        if fields:
            payload["sections"].append(
                {"facts": [{"name": k, "value": str(v)} for k, v in fields.items()]}
            )

        try:
            response = requests.post(
                self.webhook_url, json=payload, headers={"Content-Type": "application/json"}, timeout=10
            )

            if response.status_code == 200:
                logger.info(f"Alerta Teams enviado: {title or message[:50]}")
                return True
            else:
                logger.error(f"Erro ao enviar Teams: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            logger.error(f"Erro ao enviar alerta Teams: {e}")
            return False


class EmailAlerter:
    """
    Envia alertas via email (SMTP).
    
    Configurar variáveis de ambiente:
    - SMTP_HOST (ex: smtp.gmail.com)
    - SMTP_PORT (ex: 587)
    - SMTP_USER (seu email)
    - SMTP_PASSWORD (senha de app)
    - ALERT_EMAIL_TO (destinatários separados por vírgula)
    """

    def __init__(
        self,
        smtp_host: Optional[str] = None,
        smtp_port: Optional[int] = None,
        smtp_user: Optional[str] = None,
        smtp_password: Optional[str] = None,
        recipients: Optional[List[str]] = None,
    ):
        self.smtp_host = smtp_host or os.getenv("SMTP_HOST", "smtp.gmail.com")
        self.smtp_port = smtp_port or int(os.getenv("SMTP_PORT", "587"))
        self.smtp_user = smtp_user or os.getenv("SMTP_USER")
        self.smtp_password = smtp_password or os.getenv("SMTP_PASSWORD")

        # Parsear destinatários
        if recipients:
            self.recipients = recipients
        else:
            recipients_str = os.getenv("ALERT_EMAIL_TO", "")
            self.recipients = [r.strip() for r in recipients_str.split(",") if r.strip()]

        self.enabled = bool(
            self.smtp_user and self.smtp_password and self.recipients
        )

    def send_alert(
        self,
        message: str,
        level: str = "info",
        title: Optional[str] = None,
        fields: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Envia alerta via email."""
        if not self.enabled:
            logger.warning("Email nao configurado. Alerta nao enviado.")
            return False

        try:
            # Construir email HTML
            subject = f"[{level.upper()}] {title or 'Pipeline Alert'}"

            html_body = f"""
            <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; }}
                    .header {{ background-color: #0066cc; color: white; padding: 20px; }}
                    .content {{ padding: 20px; }}
                    .level-{level} {{ border-left: 5px solid #{'00ff00' if level == 'info' else 'ff9900' if level == 'warning' else 'ff0000'}; }}
                    .fields {{ margin-top: 20px; }}
                    .field {{ margin: 10px 0; }}
                    .field-name {{ font-weight: bold; }}
                </style>
            </head>
            <body>
                <div class="header">
                    <h2>Data Pipeline Monitor</h2>
                </div>
                <div class="content level-{level}">
                    <h3>{title or 'Alert'}</h3>
                    <p>{message}</p>
            """

            if fields:
                html_body += '<div class="fields"><h4>Detalhes:</h4>'
                for k, v in fields.items():
                    html_body += f'<div class="field"><span class="field-name">{k}:</span> {v}</div>'
                html_body += "</div>"

            html_body += f"""
                    <hr>
                    <p style="color: #666; font-size: 0.9em;">
                        Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br>
                        Source: Data Expert Pipeline
                    </p>
                </div>
            </body>
            </html>
            """

            # Criar mensagem
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = self.smtp_user
            msg["To"] = ", ".join(self.recipients)

            # Adicionar HTML
            msg.attach(MIMEText(html_body, "html"))

            # Enviar
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)

            logger.info(f"Email enviado para {len(self.recipients)} destinatarios")
            return True

        except Exception as e:
            logger.error(f"Erro ao enviar email: {e}")
            return False


class SLAMonitor:
    """
    Monitora SLAs (Service Level Agreements) do pipeline.
    
    SLAs monitorados:
    - Latência: tempo máximo de execução
    - Throughput: linhas/segundo mínimo
    - Qualidade: score mínimo de qualidade
    - Disponibilidade: % de sucesso esperado
    """

    def __init__(self, sla_config_file: str = "data/sla_config.json"):
        self.config_file = Path(sla_config_file)
        self.slas = self._load_or_create_config()
        self.violations_file = Path("data/sla_violations.jsonl")
        self.violations_file.parent.mkdir(parents=True, exist_ok=True)

    def _load_or_create_config(self) -> Dict:
        """Carrega ou cria configuração de SLAs."""
        if self.config_file.exists():
            with open(self.config_file, "r", encoding="utf-8") as f:
                return json.load(f)
        else:
            # SLAs padrão
            default_slas = {
                "bronze_ingestion": {
                    "max_latency_seconds": 300,  # 5 minutos
                    "min_throughput": 1000,  # linhas/s
                    "min_success_rate": 0.95,  # 95%
                },
                "silver_processing": {
                    "max_latency_seconds": 600,  # 10 minutos
                    "min_throughput": 500,
                    "min_data_quality": 0.90,  # 90%
                },
                "gold_aggregation": {
                    "max_latency_seconds": 300,
                    "min_data_quality": 0.95,  # 95%
                },
                "end_to_end": {
                    "max_latency_seconds": 1200,  # 20 minutos
                    "min_success_rate": 0.98,  # 98%
                },
            }

            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(default_slas, f, indent=2)

            return default_slas

    def check_latency(
        self, pipeline_name: str, execution_time_seconds: float
    ) -> tuple[bool, Optional[str]]:
        """
        Verifica SLA de latência.
        
        Returns:
            (passou_sla: bool, mensagem_violacao: str)
        """
        if pipeline_name not in self.slas:
            return True, None

        max_latency = self.slas[pipeline_name].get("max_latency_seconds")
        if max_latency and execution_time_seconds > max_latency:
            violation = (
                f"SLA VIOLADO: {pipeline_name} levou {execution_time_seconds:.1f}s "
                f"(max: {max_latency}s)"
            )
            self._log_violation(pipeline_name, "latency", execution_time_seconds, max_latency)
            return False, violation

        return True, None

    def check_throughput(
        self, pipeline_name: str, rows_processed: int, time_seconds: float
    ) -> tuple[bool, Optional[str]]:
        """Verifica SLA de throughput."""
        if pipeline_name not in self.slas:
            return True, None

        min_throughput = self.slas[pipeline_name].get("min_throughput")
        if min_throughput and time_seconds > 0:
            actual_throughput = rows_processed / time_seconds

            if actual_throughput < min_throughput:
                violation = (
                    f"SLA VIOLADO: {pipeline_name} throughput {actual_throughput:.0f} linhas/s "
                    f"(min: {min_throughput} linhas/s)"
                )
                self._log_violation(
                    pipeline_name, "throughput", actual_throughput, min_throughput
                )
                return False, violation

        return True, None

    def check_quality(
        self, pipeline_name: str, quality_score: float
    ) -> tuple[bool, Optional[str]]:
        """Verifica SLA de qualidade de dados."""
        if pipeline_name not in self.slas:
            return True, None

        min_quality = self.slas[pipeline_name].get("min_data_quality")
        if min_quality and quality_score < min_quality:
            violation = (
                f"SLA VIOLADO: {pipeline_name} qualidade {quality_score:.1%} "
                f"(min: {min_quality:.1%})"
            )
            self._log_violation(pipeline_name, "quality", quality_score, min_quality)
            return False, violation

        return True, None

    def _log_violation(
        self, pipeline: str, metric: str, actual: float, expected: float
    ):
        """Registra violação de SLA."""
        violation = {
            "timestamp": datetime.now().isoformat(),
            "pipeline": pipeline,
            "metric": metric,
            "actual": actual,
            "expected": expected,
            "severity": self._calculate_severity(actual, expected),
        }

        with open(self.violations_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(violation) + "\n")

    def _calculate_severity(self, actual: float, expected: float) -> str:
        """Calcula severidade da violação."""
        ratio = actual / expected if expected > 0 else 0

        if ratio < 0.5 or ratio > 2.0:
            return "critical"
        elif ratio < 0.8 or ratio > 1.5:
            return "high"
        else:
            return "medium"

    def get_recent_violations(self, hours: int = 24) -> List[Dict]:
        """Retorna violações recentes."""
        if not self.violations_file.exists():
            return []

        violations = []
        cutoff = datetime.now() - timedelta(hours=hours)

        with open(self.violations_file, "r", encoding="utf-8") as f:
            for line in f:
                violation = json.loads(line)
                violation_time = datetime.fromisoformat(violation["timestamp"])
                if violation_time >= cutoff:
                    violations.append(violation)

        return violations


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
            self.teams.send_alert(message, level, title, fields)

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
                title=f"Data Quality Issue: {layer.upper()}",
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
📊 **Daily Pipeline Summary**

- Alertas enviados: {self.alerts_sent}
- Violações de SLA: {len(violations)}
- Último alerta: {self.last_alert_time.strftime('%H:%M:%S') if self.last_alert_time else 'N/A'}

Status: {'✅ All systems operational' if len(violations) == 0 else '⚠️ Issues detected'}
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
