"""
Unit Tests - Security Decorators
=================================

Testa os decorators de segurança (@require_permission, @require_any_permission, @audit_action).

Coverage:
- @require_permission: Bloqueia execução sem permissão
- @require_any_permission: Verifica múltiplas permissões (OR)
- @audit_action: Log sem bloqueio

Autor: Equipe Santander Data Engineering
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from fastapi import HTTPException

from src.security.decorators import (
    require_permission,
    require_any_permission,
    audit_action,
    init_security
)
from src.security.rbac_manager import Role, Permission, User


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture(autouse=True)
def mock_security_components():
    """Mock global para get_rbac_manager e get_audit_logger"""
    mock_rbac = Mock()
    mock_audit = Mock()
    
    # RBAC mock com lógica realista baseada em roles
    def check_permission_side_effect(user, permission):
        """Simula permissões reais baseadas no role"""
        if user.role == Role.ADMIN:
            return True  # Admin tem todas as permissões
        elif user.role == Role.ANALYST:
            # Analyst tem apenas read permissions
            return permission in [Permission.READ_BRONZE, Permission.READ_SILVER, Permission.READ_GOLD]
        elif user.role == Role.VIEWER:
            # Viewer tem apenas READ_GOLD
            return permission == Permission.READ_GOLD
        return False
    
    def has_any_permission_side_effect(user, permissions):
        """Verifica se user tem QUALQUER uma das permissões"""
        return any(check_permission_side_effect(user, perm) for perm in permissions)
    
    mock_rbac.check_permission.side_effect = check_permission_side_effect
    mock_rbac.has_any_permission.side_effect = has_any_permission_side_effect
    
    # Patch para forçar uso de HTTPException (não abort/werkzeug)
    with patch('src.security.decorators.get_rbac_manager', return_value=mock_rbac):
        with patch('src.security.decorators.get_audit_logger', return_value=mock_audit):
            with patch('src.security.decorators.abort', None):  # Force HTTPException
                with patch('src.security.decorators.request', None):  # Evita erros de Flask context
                    yield {'rbac': mock_rbac, 'audit': mock_audit}


@pytest.fixture
def admin_user():
    """Usuário ADMIN"""
    return User(
        id="admin_001",
        username="admin",
        role=Role.ADMIN,
        email="admin@santander.com.br",
        ip_address="192.168.1.1"
    )


@pytest.fixture
def analyst_user():
    """Usuário ANALYST (read-only)"""
    return User(
        id="analyst_001",
        username="analyst",
        role=Role.ANALYST,
        email="analyst@santander.com.br",
        ip_address="192.168.1.2"
    )


@pytest.fixture
def mock_request():
    """Mock de FastAPI Request"""
    request = Mock()
    request.client = Mock()
    request.client.host = "192.168.1.100"
    request.headers = {"user-agent": "test-agent"}
    return request


# ============================================================================
# Tests - @require_permission
# ============================================================================

def test_require_permission_allows_authorized_user(admin_user, mock_request):
    """Usuário com permissão deve executar função"""
    
    @require_permission(Permission.DELETE_DATA)
    def delete_resource(user: User):
        return "deleted"
    
    # Mock request.state.user
    mock_request.state = Mock()
    mock_request.state.user = admin_user
    
    # Executar função
    with patch('src.security.decorators.get_audit_logger'):
        result = delete_resource(user=admin_user)
    
    assert result == "deleted"


def test_require_permission_blocks_unauthorized_user(analyst_user, mock_request):
    """Usuário SEM permissão deve receber 403 Forbidden"""
    
    @require_permission(Permission.DELETE_DATA)
    def delete_resource(user: User):
        return "deleted"
    
    # Mock request.state.user
    mock_request.state = Mock()
    mock_request.state.user = analyst_user
    
    # Deve lançar HTTPException 403
    with pytest.raises(HTTPException) as exc_info:
        with patch('src.security.decorators.get_audit_logger'):
            delete_resource(user=analyst_user)
    
    assert exc_info.value.status_code == 403
    assert "permission" in exc_info.value.detail.lower()


def test_require_permission_logs_attempt(admin_user):
    """Decorator deve logar tentativa de acesso"""
    mock_audit = Mock()
    
    @require_permission(Permission.READ_SILVER)
    def read_data(user: User):
        return "data"
    
    with patch('src.security.decorators.get_audit_logger', return_value=mock_audit):
        result = read_data(user=admin_user)
    
    # Verificar que audit.log foi chamado
    mock_audit.log.assert_called_once()
    call_args = mock_audit.log.call_args[1]
    
    assert call_args["user_id"] == admin_user.id
    assert call_args["username"] == admin_user.username
    assert call_args["action"] == "READ_DATA"  # Ação é o nome da função em uppercase
    assert call_args["success"] is True


def test_require_permission_string_conversion(admin_user):
    """Decorator deve aceitar string e converter para Permission"""
    
    @require_permission("READ_SILVER")
    def read_data(user: User):
        return "data"
    
    with patch('src.security.decorators.get_audit_logger'):
        result = read_data(user=admin_user)
    
    assert result == "data"


# ============================================================================
# Tests - @require_any_permission
# ============================================================================

def test_require_any_permission_allows_with_one(analyst_user):
    """Usuário com ALGUMA das permissões deve executar"""
    
    @require_any_permission(Permission.READ_SILVER, Permission.WRITE_SILVER)
    def access_silver(user: User):
        return "accessed"
    
    # ANALYST tem READ_SILVER mas não WRITE_SILVER
    with patch('src.security.decorators.get_audit_logger'):
        result = access_silver(user=analyst_user)
    
    assert result == "accessed"


def test_require_any_permission_blocks_without_any(analyst_user):
    """Usuário SEM NENHUMA das permissões deve ser bloqueado"""
    
    @require_any_permission(Permission.DELETE_DATA, Permission.MANAGE_USERS)
    def admin_action(user: User):
        return "executed"
    
    # ANALYST não tem nenhuma dessas permissions
    with pytest.raises(HTTPException) as exc_info:
        with patch('src.security.decorators.get_audit_logger'):
            admin_action(user=analyst_user)
    
    assert exc_info.value.status_code == 403


def test_require_any_permission_with_strings(admin_user):
    """Decorator deve aceitar strings"""
    
    @require_any_permission("READ_BRONZE", "WRITE_BRONZE")
    def bronze_action(user: User):
        return "success"
    
    with patch('src.security.decorators.get_audit_logger'):
        result = bronze_action(user=admin_user)
    
    assert result == "success"


# ============================================================================
# Tests - @audit_action
# ============================================================================

def test_audit_action_logs_success(admin_user):
    """@audit_action deve logar execução bem-sucedida"""
    mock_audit = Mock()
    
    @audit_action("test_action", "test_resource")
    def do_something(user: User):
        return "done"
    
    with patch('src.security.decorators.get_audit_logger', return_value=mock_audit):
        result = do_something(user=admin_user)
    
    assert result == "done"
    
    # Verificar log
    mock_audit.log.assert_called_once()
    call_args = mock_audit.log.call_args[1]
    
    assert call_args["action"] == "TEST_ACTION"  # Ação é convertida para uppercase
    assert call_args["resource"] == "test_resource"
    assert call_args["success"] is True
    assert call_args["error_message"] is None


def test_audit_action_logs_failure(admin_user):
    """@audit_action deve logar falhas (exceptions)"""
    mock_audit = Mock()
    
    @audit_action("failing_action", "test_resource")
    def failing_function(user: User):
        raise ValueError("Test error")
    
    with patch('src.security.decorators.get_audit_logger', return_value=mock_audit):
        with pytest.raises(ValueError):
            failing_function(user=admin_user)
    
    # Verificar que logou a falha
    mock_audit.log.assert_called_once()
    call_args = mock_audit.log.call_args[1]
    
    assert call_args["success"] is False
    assert "Test error" in call_args["error_message"]


def test_audit_action_does_not_block(analyst_user):
    """@audit_action NÃO deve bloquear execução (sem RBAC check)"""
    
    @audit_action("public_action", "public_resource")
    def public_function(user: User):
        return "public_data"
    
    # ANALYST pode executar mesmo sem permissões especiais
    with patch('src.security.decorators.get_audit_logger'):
        result = public_function(user=analyst_user)
    
    assert result == "public_data"


# ============================================================================
# Tests - init_security
# ============================================================================

def test_init_security():
    """Testa inicialização dos componentes de segurança"""
    # Mock das classes para evitar conexão PostgreSQL real
    with patch('src.security.decorators.RBACManager') as mock_rbac_class:
        with patch('src.security.decorators.AuditLogger') as mock_audit_class:
            mock_rbac_instance = Mock()
            mock_audit_instance = Mock()
            mock_rbac_class.return_value = mock_rbac_instance
            mock_audit_class.return_value = mock_audit_instance
            
            init_security("postgresql://test")
            
            # Verificar que as classes foram instanciadas
            mock_rbac_class.assert_called_once()
            mock_audit_class.assert_called_once_with("postgresql://test")


# ============================================================================
# Tests - Edge Cases
# ============================================================================

def test_require_permission_without_user():
    """Decorator deve falhar se user não existe"""
    
    @require_permission(Permission.READ_SILVER)
    def read_data():
        return "data"
    
    # Sem passar user deve lançar erro
    with pytest.raises(Exception):  # KeyError ou AttributeError
        with patch('src.security.decorators.get_audit_logger'):
            read_data()


def test_require_permission_invalid_permission_string():
    """Decorator deve falhar com permission string inválida"""
    
    @require_permission("INVALID_PERMISSION")
    def do_action(user: User):
        return "done"
    
    admin = User("admin", "admin", Role.ADMIN, "admin@test.com", "127.0.0.1")
    
    # Decorator captura KeyError e lança HTTPException 500
    with pytest.raises(HTTPException) as exc_info:
        with patch('src.security.decorators.get_audit_logger'):
            do_action(user=admin)
    
    assert exc_info.value.status_code == 500
    assert "inválida" in exc_info.value.detail.lower()


def test_decorator_preserves_function_metadata(admin_user):
    """Decorator deve preservar __name__ e __doc__ da função original"""
    
    @require_permission(Permission.READ_GOLD)
    def original_function(user: User):
        """This is the docstring"""
        return "result"
    
    assert original_function.__name__ == "original_function"
    assert original_function.__doc__ == "This is the docstring"


# ============================================================================
# Test Summary
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=src.security.decorators", "--cov-report=term-missing"])
