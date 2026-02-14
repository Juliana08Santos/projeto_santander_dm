"""
Módulo de Segurança - RBAC e Auditoria
=============================================

Este módulo implementa:
- RBAC (Role-Based Access Control)
- Auditoria de operações (LGPD compliance)
- Decorators para controle de acesso
- JWT handling

Autor: Equipe Santander Data Engineering
Data: 2026-02-13
"""

from src.security.rbac_manager import (
    RBACManager,
    Role,
    Permission,
    User
)
from src.security.audit_logger import AuditLogger, AuditLog
from src.security.decorators import require_permission
from src.security.jwt_handler import JWTHandler, create_access_token, decode_access_token

__all__ = [
    "RBACManager",
    "Role",
    "Permission",
    "User",
    "AuditLogger",
    "AuditLog",
    "require_permission",
    "JWTHandler",
    "create_access_token",
    "decode_access_token",
]
