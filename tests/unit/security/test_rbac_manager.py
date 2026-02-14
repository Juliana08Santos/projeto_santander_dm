"""
Unit Tests - RBAC Manager
==========================

Testa o sistema de controle de acesso baseado em roles (RBAC).

Coverage:
- 4 roles (ADMIN, DATA_ENGINEER, ANALYST, VIEWER)
- 10 permissions (read/write por layer)
- Hierarchical permissions
- Permission checking logic

Autor: Equipe Santander Data Engineering
"""

import pytest
from src.security.rbac_manager import (
    RBACManager,
    Role,
    Permission,
    User,
    get_rbac_manager
)


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def rbac_manager():
    """Retorna instância do RBACManager"""
    return RBACManager()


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
def engineer_user():
    """Usuário DATA_ENGINEER"""
    return User(
        id="eng_001",
        username="engineer",
        role=Role.DATA_ENGINEER,
        email="engineer@santander.com.br",
        ip_address="192.168.1.2"
    )


@pytest.fixture
def analyst_user():
    """Usuário ANALYST"""
    return User(
        id="analyst_001",
        username="analyst",
        role=Role.ANALYST,
        email="analyst@santander.com.br",
        ip_address="192.168.1.3"
    )


@pytest.fixture
def viewer_user():
    """Usuário VIEWER"""
    return User(
        id="viewer_001",
        username="viewer",
        role=Role.VIEWER,
        email="viewer@santander.com.br",
        ip_address="192.168.1.4"
    )


# ============================================================================
# Tests - Role Permissions
# ============================================================================

def test_admin_has_all_permissions(rbac_manager, admin_user):
    """ADMIN deve ter TODAS as 10 permissions"""
    permissions = rbac_manager.get_user_permissions(admin_user)
    
    assert len(permissions) == 10
    assert Permission.READ_BRONZE in permissions
    assert Permission.WRITE_BRONZE in permissions
    assert Permission.READ_SILVER in permissions
    assert Permission.WRITE_SILVER in permissions
    assert Permission.READ_GOLD in permissions
    assert Permission.WRITE_GOLD in permissions
    assert Permission.DELETE_DATA in permissions
    assert Permission.VIEW_PII in permissions
    assert Permission.MANAGE_USERS in permissions
    assert Permission.VIEW_AUDIT_LOGS in permissions


def test_engineer_permissions(rbac_manager, engineer_user):
    """DATA_ENGINEER deve ter 6 permissions (read bronze, write silver/gold, view PII)"""
    permissions = rbac_manager.get_user_permissions(engineer_user)
    
    assert len(permissions) == 6
    assert Permission.READ_BRONZE in permissions
    assert Permission.READ_SILVER in permissions
    assert Permission.WRITE_SILVER in permissions
    assert Permission.READ_GOLD in permissions
    assert Permission.WRITE_GOLD in permissions
    assert Permission.VIEW_PII in permissions
    
    # Não deve ter
    assert Permission.WRITE_BRONZE not in permissions
    assert Permission.DELETE_DATA not in permissions
    assert Permission.MANAGE_USERS not in permissions
    assert Permission.VIEW_AUDIT_LOGS not in permissions


def test_analyst_permissions(rbac_manager, analyst_user):
    """ANALYST deve ter 2 permissions (read-only silver/gold)"""
    permissions = rbac_manager.get_user_permissions(analyst_user)
    
    assert len(permissions) == 2
    assert Permission.READ_SILVER in permissions
    assert Permission.READ_GOLD in permissions
    
    # Não deve ter write nem auditoria
    assert Permission.WRITE_BRONZE not in permissions
    assert Permission.WRITE_SILVER not in permissions
    assert Permission.WRITE_GOLD not in permissions
    assert Permission.VIEW_AUDIT_LOGS not in permissions


def test_viewer_permissions(rbac_manager, viewer_user):
    """VIEWER deve ter apenas 1 permission (read-only gold)"""
    permissions = rbac_manager.get_user_permissions(viewer_user)
    
    assert len(permissions) == 1
    assert Permission.READ_GOLD in permissions
    
    # Não deve ter nenhuma write
    assert Permission.WRITE_GOLD not in permissions
    assert Permission.DELETE_DATA not in permissions


# ============================================================================
# Tests - Permission Checking
# ============================================================================

def test_check_permission_admin_allowed(rbac_manager, admin_user):
    """ADMIN deve ter acesso a DELETE_DATA"""
    assert rbac_manager.check_permission(admin_user, Permission.DELETE_DATA) is True


def test_check_permission_engineer_denied(rbac_manager, engineer_user):
    """DATA_ENGINEER NÃO deve ter acesso a DELETE_DATA"""
    assert rbac_manager.check_permission(engineer_user, Permission.DELETE_DATA) is False


def test_check_permission_analyst_read_silver(rbac_manager, analyst_user):
    """ANALYST deve ter acesso a READ_SILVER"""
    assert rbac_manager.check_permission(analyst_user, Permission.READ_SILVER) is True


def test_check_permission_analyst_write_silver_denied(rbac_manager, analyst_user):
    """ANALYST NÃO deve ter acesso a WRITE_SILVER"""
    assert rbac_manager.check_permission(analyst_user, Permission.WRITE_SILVER) is False


def test_check_permission_viewer_read_gold(rbac_manager, viewer_user):
    """VIEWER deve ter acesso a READ_GOLD"""
    assert rbac_manager.check_permission(viewer_user, Permission.READ_GOLD) is True


def test_check_permission_viewer_read_silver_denied(rbac_manager, viewer_user):
    """VIEWER NÃO deve ter acesso a READ_SILVER"""
    assert rbac_manager.check_permission(viewer_user, Permission.READ_SILVER) is False


# ============================================================================
# Tests - Has Any Permission
# ============================================================================

def test_has_any_permission_admin(rbac_manager, admin_user):
    """ADMIN deve ter ALGUMA das permissions listadas"""
    result = rbac_manager.has_any_permission(
        admin_user,
        [Permission.READ_SILVER, Permission.WRITE_SILVER]
    )
    assert result is True


def test_has_any_permission_analyst(rbac_manager, analyst_user):
    """ANALYST deve ter READ_SILVER mas não WRITE_SILVER"""
    result = rbac_manager.has_any_permission(
        analyst_user,
        [Permission.READ_SILVER, Permission.WRITE_SILVER]
    )
    assert result is True  # Tem ao menos READ_SILVER


def test_has_any_permission_viewer_denied(rbac_manager, viewer_user):
    """VIEWER NÃO deve ter NENHUMA das permissions de write"""
    result = rbac_manager.has_any_permission(
        viewer_user,
        [Permission.WRITE_BRONZE, Permission.WRITE_SILVER, Permission.DELETE_DATA]
    )
    assert result is False


# ============================================================================
# Tests - Has All Permissions
# ============================================================================

def test_has_all_permissions_admin(rbac_manager, admin_user):
    """ADMIN deve ter TODAS as permissions listadas"""
    result = rbac_manager.has_all_permissions(
        admin_user,
        [Permission.READ_SILVER, Permission.WRITE_SILVER, Permission.DELETE_DATA]
    )
    assert result is True


def test_has_all_permissions_engineer_partial(rbac_manager, engineer_user):
    """DATA_ENGINEER não deve ter DELETE_DATA (falta 1)"""
    result = rbac_manager.has_all_permissions(
        engineer_user,
        [Permission.READ_SILVER, Permission.WRITE_SILVER, Permission.DELETE_DATA]
    )
    assert result is False  # Falta DELETE_DATA


def test_has_all_permissions_analyst_denied(rbac_manager, analyst_user):
    """ANALYST não deve ter write permissions"""
    result = rbac_manager.has_all_permissions(
        analyst_user,
        [Permission.READ_SILVER, Permission.WRITE_SILVER]
    )
    assert result is False


# ============================================================================
# Tests - Layer Access
# ============================================================================

def test_can_access_layer_admin(rbac_manager, admin_user):
    """ADMIN deve acessar todos os layers"""
    assert rbac_manager.can_access_layer(admin_user, "bronze") is True
    assert rbac_manager.can_access_layer(admin_user, "silver") is True
    assert rbac_manager.can_access_layer(admin_user, "gold") is True


def test_can_access_layer_engineer(rbac_manager, engineer_user):
    """DATA_ENGINEER deve acessar todos os layers"""
    assert rbac_manager.can_access_layer(engineer_user, "bronze") is True
    assert rbac_manager.can_access_layer(engineer_user, "silver") is True
    assert rbac_manager.can_access_layer(engineer_user, "gold") is True


def test_can_access_layer_analyst(rbac_manager, analyst_user):
    """ANALYST deve acessar apenas silver e gold"""
    assert rbac_manager.can_access_layer(analyst_user, "bronze") is False
    assert rbac_manager.can_access_layer(analyst_user, "silver") is True
    assert rbac_manager.can_access_layer(analyst_user, "gold") is True


def test_can_access_layer_viewer(rbac_manager, viewer_user):
    """VIEWER deve acessar apenas gold"""
    assert rbac_manager.can_access_layer(viewer_user, "bronze") is False
    assert rbac_manager.can_access_layer(viewer_user, "silver") is False
    assert rbac_manager.can_access_layer(viewer_user, "gold") is True


def test_can_access_layer_invalid(rbac_manager, admin_user):
    """Layer inválido deve levantar ValueError"""
    with pytest.raises(ValueError, match="Camada inválida"):
        rbac_manager.can_access_layer(admin_user, "platinum")


# ============================================================================
# Tests - Get Accessible Layers
# ============================================================================

def test_get_accessible_layers_admin(rbac_manager, admin_user):
    """ADMIN deve ter acesso a todos os 3 layers"""
    layers = rbac_manager.get_accessible_layers(admin_user)
    assert len(layers) == 3
    assert "bronze" in layers
    assert "silver" in layers
    assert "gold" in layers


def test_get_accessible_layers_engineer(rbac_manager, engineer_user):
    """DATA_ENGINEER deve ter acesso a todos os 3 layers"""
    layers = rbac_manager.get_accessible_layers(engineer_user)
    assert len(layers) == 3


def test_get_accessible_layers_analyst(rbac_manager, analyst_user):
    """ANALYST deve ter acesso a 2 layers (silver, gold)"""
    layers = rbac_manager.get_accessible_layers(analyst_user)
    assert len(layers) == 2
    assert "silver" in layers
    assert "gold" in layers
    assert "bronze" not in layers


def test_get_accessible_layers_viewer(rbac_manager, viewer_user):
    """VIEWER deve ter acesso a apenas 1 layer (gold)"""
    layers = rbac_manager.get_accessible_layers(viewer_user)
    assert len(layers) == 1
    assert "gold" in layers


# ============================================================================
# Tests - Singleton Pattern
# ============================================================================

def test_singleton_pattern():
    """get_rbac_manager() deve retornar sempre a mesma instância"""
    manager1 = get_rbac_manager()
    manager2 = get_rbac_manager()
    
    assert manager1 is manager2


# ============================================================================
# Tests - User Dataclass
# ============================================================================

def test_user_creation():
    """Testa criação de User dataclass"""
    user = User(
        id="test_001",
        username="test_user",
        role=Role.ANALYST,
        email="test@santander.com.br",
        ip_address="192.168.1.100"
    )
    
    assert user.id == "test_001"
    assert user.username == "test_user"
    assert user.role == Role.ANALYST
    assert user.email == "test@santander.com.br"
    assert user.ip_address == "192.168.1.100"


def test_user_optional_fields():
    """Testa User com campos opcionais None"""
    user = User(
        id="test_002",
        username="test_user2",
        role=Role.VIEWER,
        email=None,
        ip_address="unknown"
    )
    
    assert user.email is None
    assert user.ip_address == "unknown"


# ============================================================================
# Tests - Edge Cases
# ============================================================================

def test_empty_permissions_list(rbac_manager, admin_user):
    """has_any_permission com lista vazia deve retornar False"""
    result = rbac_manager.has_any_permission(admin_user, [])
    assert result is False


def test_empty_permissions_list_all(rbac_manager, admin_user):
    """has_all_permissions com lista vazia deve retornar True (vacuously true)"""
    result = rbac_manager.has_all_permissions(admin_user, [])
    assert result is True


# ============================================================================
# Test Summary
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=src.security.rbac_manager", "--cov-report=term-missing"])
