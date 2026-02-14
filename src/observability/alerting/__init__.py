"""
Alerting Module
===============

Alert management, rules, and notification channels for pipeline monitoring.

Components:
- AlertChannels: Slack, Teams, Email notification senders
- SLAMonitor: Service Level Agreement monitoring
- MonitoringManager: Central alert management
"""

from .alert_channels import SlackAlerter, TeamsAlerter, EmailAlerter
from .sla_monitor import SLAMonitor
from .alert_manager import MonitoringManager

__all__ = [
    'SlackAlerter',
    'TeamsAlerter',
    'EmailAlerter',
    'SLAMonitor',
    'MonitoringManager'
]
