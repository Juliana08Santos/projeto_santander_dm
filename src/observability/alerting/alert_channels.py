"""
Alert Notification Channels
===========================

Sends alerts to multiple notification platforms:
- Slack (via webhooks)
- Microsoft Teams (via webhooks)  
- Email (via SMTP)

Author: Data Expert Pipeline
Date: 2026-02-14
"""

import os
import json
import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import Dict, List, Optional, Any
import logging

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
            "attachments": [
                {
                    "color": colors.get(level, "#cccccc"),
                    "pretext": f"*{title or 'Pipeline Alert'}*",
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
