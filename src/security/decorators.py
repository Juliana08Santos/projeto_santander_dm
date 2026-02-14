"""
Decorators de Segurança - Controle de Acesso em Funções
========================================================

Este módulo fornece decorators para proteger funções/endpoints com RBAC.

Features:
- @require_permission: Verifica permissão antes de executar função
- @require_any_permission: Requer pelo menos uma permissão
- @audit_action: Registra ação no audit log automaticamente
- Integração com FastAPI/Flask/plain Python
- Thread-safe

Exemplos:
    >>> from src.security.decorators import require_permission
    >>> 
    >>> @require_permission("read_silver")
    >>> def get_silver_data():
    ...     return query_database("silver.stock_prices")
    >>> 
    >>> # Usuário sem permissão → 403 Forbidden
    >>> # Usuário com permissão → Executa normalmente
"""

from functools import wraps
from typing import Callable, List, Optional, Any
import logging
from flask import request, g, abort
from src.security.rbac_manager import RBACManager, Permission, User
from src.security.audit_logger import AuditLogger

# Logger estruturado
logger = logging.getLogger(__name__)

# Instâncias globais (inicializadas pelo app)
_rbac_manager: Optional[RBACManager] = None
_audit_logger: Optional[AuditLogger] = None


def init_security(audit_database_url: str):
    """
    Inicializa os componentes de segurança (chamar no startup do app).
    
    Args:
        audit_database_url: URL PostgreSQL para audit logs
        
    Exemplos:
        >>> # Em app.py ou main.py
        >>> from src.security.decorators import init_security
        >>> init_security("postgresql://localhost:5432/compliance")
    """
    global _rbac_manager, _audit_logger
    _rbac_manager = RBACManager()
    _audit_logger = AuditLogger(audit_database_url)
    logger.info("Componentes de segurança inicializados")


def require_permission(permission: str) -> Callable:
    """
    Decorator para proteger funções com verificação de permissão RBAC.
    
    Verifica se o usuário atual (em g.current_user do Flask/FastAPI) tem
    a permissão necessária. Se não tiver, retorna 403 Forbidden.
    
    Registra automaticamente a tentativa no audit log.
    
    Args:
        permission: Nome da permissão (ex: "read_silver", "delete_data")
        
    Returns:
        Decorator function
        
    Raises:
        HTTPException: 403 Forbidden se usuário não tem permissão
        
    Exemplos:
        >>> from src.security.decorators import require_permission
        >>> 
        >>> @require_permission("read_silver")
        >>> def get_silver_stocks():
        ...     return {"data": [...]}
        >>> 
        >>> @require_permission("delete_data")
        >>> def delete_old_data():
        ...     # Apenas admin pode executar
        ...     return {"deleted": 1000}
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            # Obter usuário do contexto (Flask/FastAPI injetam em g ou request.state)
            user = getattr(g, "current_user", None)
            
            if user is None:
                logger.error("Usuário não autenticado tentou acessar função protegida")
                abort(401, "Autenticação necessária")
            
            # Converter string → Enum
            try:
                perm_enum = Permission[permission.upper()]
            except KeyError:
                logger.error(f"Permissão inválida: {permission}")
                abort(500, f"Permissão inválida: {permission}")
            
            # Verificar permissão
            if _rbac_manager is None:
                logger.error("RBACManager não inicializado. Chame init_security() primeiro")
                abort(500, "Sistema de segurança não configurado")
            
            has_permission = _rbac_manager.check_permission(user, perm_enum)
            
            # Registrar no audit log
            if _audit_logger is not None:
                _audit_logger.log(
                    user_id=user.id,
                    username=user.username,
                    action=func.__name__.upper(),
                    resource=f"{func.__module__}.{func.__name__}",
                    success=has_permission,
                    ip_address=getattr(request, "remote_addr", None) if request else None,
                    user_agent=getattr(request, "user_agent", {}).get("string", None) if request else None,
                    error_message=f"Permission denied: {permission}" if not has_permission else None,
                )
            
            # Bloquear se não tem permissão
            if not has_permission:
                logger.warning(
                    f"Acesso negado: user={user.username}, "
                    f"permission={permission}, function={func.__name__}"
                )
                abort(403, f"Acesso negado. Permissão necessária: {permission}")
            
            # Executar função
            logger.info(f"Acesso autorizado: {user.username} → {func.__name__}")
            return func(*args, **kwargs)
        
        return wrapper
    return decorator


def require_any_permission(*permissions: str) -> Callable:
    """
    Decorator que requer QUALQUER uma das permissões listadas.
    
    Útil quando múltiplas permissões podem dar acesso à mesma função.
    
    Args:
        *permissions: Nomes das permissões aceitas
        
    Returns:
        Decorator function
        
    Exemplos:
        >>> @require_any_permission("read_silver", "read_gold")
        >>> def get_market_data():
        ...     # Analyst (read_silver) OU Viewer (read_gold) podem acessar
        ...     return {"data": [...]}
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            user = getattr(g, "current_user", None)
            
            if user is None:
                abort(401, "Autenticação necessária")
            
            # Converter strings → Enums
            perm_enums = []
            for perm in permissions:
                try:
                    perm_enums.append(Permission[perm.upper()])
                except KeyError:
                    logger.error(f"Permissão inválida: {perm}")
                    abort(500, f"Permissão inválida: {perm}")
            
            # Verificar se tem QUALQUER permissão
            if _rbac_manager is None:
                abort(500, "Sistema de segurança não configurado")
            
            has_any = _rbac_manager.has_any_permission(user, perm_enums)
            
            # Audit log
            if _audit_logger is not None:
                _audit_logger.log(
                    user_id=user.id,
                    username=user.username,
                    action=func.__name__.upper(),
                    resource=f"{func.__module__}.{func.__name__}",
                    success=has_any,
                    ip_address=getattr(request, "remote_addr", None) if request else None,
                    error_message=f"Requires any of: {permissions}" if not has_any else None,
                )
            
            if not has_any:
                logger.warning(
                    f"Acesso negado: {user.username} needs one of {permissions}"
                )
                abort(403, f"Acesso negado. Requer uma das permissões: {', '.join(permissions)}")
            
            return func(*args, **kwargs)
        
        return wrapper
    return decorator


def audit_action(action: str, resource: Optional[str] = None) -> Callable:
    """
    Decorator para registrar ação no audit log (sem verificar permissão).
    
    Útil para auditar operações que não precisam de controle de acesso
    mas devem ser rastreadas para compliance.
    
    Args:
        action: Tipo de ação (ex: "LOGIN", "EXPORT_REPORT")
        resource: Recurso acessado (opcional, usa nome da função se omitido)
        
    Returns:
        Decorator function
        
    Exemplos:
        >>> @audit_action("EXPORT_REPORT")
        >>> def export_to_csv():
        ...     # Ação será registrada mas sem bloqueio
        ...     return generate_csv()
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            user = getattr(g, "current_user", None)
            
            # Se não tem usuário, não audita (pode ser função pública)
            if user is None:
                return func(*args, **kwargs)
            
            # Determinar recurso
            resource_name = resource if resource else f"{func.__module__}.{func.__name__}"
            
            # Executar função
            try:
                result = func(*args, **kwargs)
                success = True
                error_msg = None
            except Exception as e:
                success = False
                error_msg = str(e)
                raise  # Re-raise exception após logar
            finally:
                # Registrar no audit log
                if _audit_logger is not None:
                    _audit_logger.log(
                        user_id=user.id,
                        username=user.username,
                        action=action.upper(),
                        resource=resource_name,
                        success=success,
                        ip_address=getattr(request, "remote_addr", None) if request else None,
                        error_message=error_msg,
                    )
            
            return result
        
        return wrapper
    return decorator
