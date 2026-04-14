"""
Unit Tests - Audit Logger
==========================

Testa o sistema de auditoria LGPD-compliant.

Coverage:
- Logging de operações
- LGPD Art. 16 (retenção 2 anos)
- LGPD Art. 18 (direitos do titular)
- PII tracking
- Failed attempts monitoring

Autor: Equipe Santander Data Engineering
"""

import pytest
import json
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.security.audit_logger import (
    AuditLogger,
    AuditLog,
    Base,
    get_audit_logger
)


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def in_memory_db():
    """Database SQLite em memória para testes"""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return engine


@pytest.fixture
def audit_logger(in_memory_db):
    """AuditLogger com database em memória"""
    # Patch do __init__ para usar engine em memória
    with patch.object(AuditLogger, '__init__', lambda self, x: None):
        logger = AuditLogger("sqlite:///:memory:")
        logger.engine = in_memory_db
        logger.Session = sessionmaker(bind=in_memory_db)
        return logger


# ============================================================================
# Tests - Basic Logging
# ============================================================================

def test_log_successful_operation(audit_logger):
    """Testa log de operação bem-sucedida"""
    log_id = audit_logger.log(
        user_id="user_001",
        username="test_user",
        action="read_data",
        resource="silver.stock_prices",
        success=True,
        ip_address="192.168.1.100",
        user_agent="Mozilla/5.0",
        details={"rows": 100}
    )
    
    assert log_id is not None
    assert isinstance(log_id, int)
    
    # Verificar se foi salvo
    with audit_logger.session_scope() as session:
        log = session.query(AuditLog).filter_by(id=log_id).first()
        assert log is not None
        assert log.user_id == "user_001"
        assert log.username == "test_user"
        assert log.action == "READ_DATA"  # action é convertida para uppercase
        assert log.resource == "silver.stock_prices"
        assert log.success is True
        assert log.ip_address == "192.168.1.100"
        assert json.loads(log.details) == {"rows": 100}  # details é JSON string


def test_log_failed_operation(audit_logger):
    """Testa log de operação falhada"""
    log_id = audit_logger.log(
        user_id="user_002",
        username="attacker",
        action="delete_data",
        resource="gold.metrics",
        success=False,
        error_message="Permission denied",
        ip_address="203.0.113.42"
    )
    
    assert log_id is not None
    
    with audit_logger.session_scope() as session:
        log = session.query(AuditLog).filter_by(id=log_id).first()
        assert log.success is False
        assert log.error_message == "Permission denied"


def test_log_minimal_fields(audit_logger):
    """Testa log com campos mínimos (apenas obrigatórios)"""
    log_id = audit_logger.log(
        user_id="user_003",
        username="minimal_user",
        action="login",
        resource="api",
        success=True
    )
    
    assert log_id is not None
    
    with audit_logger.session_scope() as session:
        log = session.query(AuditLog).filter_by(id=log_id).first()
        assert log.ip_address is None
        assert log.user_agent is None
        assert log.error_message is None
        assert log.details is None


# ============================================================================
# Tests - Get User Activity (LGPD Art. 18)
# ============================================================================

def test_get_user_activity_empty(audit_logger):
    """Usuário sem atividade deve retornar lista vazia"""
    activity = audit_logger.get_user_activity(user_id="nonexistent_user")
    assert activity == []


def test_get_user_activity_with_logs(audit_logger):
    """Retorna atividade do usuário"""
    # Criar 3 logs para o mesmo usuário
    for i in range(3):
        audit_logger.log(
            user_id="user_activity_test",
            username="active_user",
            action=f"action_{i}",
            resource="test_resource",
            success=True
        )
    
    activity = audit_logger.get_user_activity(user_id="user_activity_test")
    
    assert len(activity) == 3
    assert all(log['user_id'] == "user_activity_test" for log in activity)


def test_get_user_activity_time_filter(audit_logger):
    """Filtrar atividade por período (últimos N dias)"""
    # Criar log antigo (simulado com data antiga)
    with audit_logger.session_scope() as session:
        old_log = AuditLog(
            user_id="time_test_user",
            username="time_test",
            action="old_action",
            resource="test",
            timestamp=datetime.utcnow() - timedelta(days=100),
            success=True
        )
        session.add(old_log)
        session.commit()
    
    # Criar log recente
    audit_logger.log(
        user_id="time_test_user",
        username="time_test",
        action="recent_action",
        resource="test",
        success=True
    )
    
    # Buscar últimos 30 dias (só deve pegar o recente)
    activity = audit_logger.get_user_activity(
        user_id="time_test_user",
        days=30
    )
    
    assert len(activity) == 1
    assert activity[0]['action'] == "RECENT_ACTION"  # action é uppercase


def test_get_user_activity_action_filter(audit_logger):
    """Filtrar atividade por tipo de ação"""
    # Criar logs com diferentes ações
    audit_logger.log("filter_user", "test", "read_data", "test", True)
    audit_logger.log("filter_user", "test", "write_data", "test", True)
    audit_logger.log("filter_user", "test", "read_data", "test", True)
    
    # Filtrar apenas "read_data"
    activity = audit_logger.get_user_activity(
        user_id="filter_user",
        action_filter="read_data"
    )
    
    assert len(activity) == 2
    assert all(log['action'] == "READ_DATA" for log in activity)  # action é uppercase


# ============================================================================
# Tests - Get Failed Attempts (Security)
# ============================================================================

def test_get_failed_attempts_empty(audit_logger):
    """Sem tentativas falhadas deve retornar lista vazia"""
    failed = audit_logger.get_failed_attempts(hours=24)
    assert failed == []


def test_get_failed_attempts_with_failures(audit_logger):
    """Retorna tentativas falhadas"""
    # Criar 2 falhas e 1 sucesso
    audit_logger.log("user1", "test", "login", "api", success=False)
    audit_logger.log("user2", "test", "delete", "data", success=False)
    audit_logger.log("user3", "test", "read", "data", success=True)
    
    failed = audit_logger.get_failed_attempts(hours=24)
    
    assert len(failed) == 2
    assert all(log['success'] is False for log in failed)


def test_get_failed_attempts_time_window(audit_logger):
    """Filtrar falhas por janela de tempo"""
    # Criar falha antiga (simulada)
    with audit_logger.session_scope() as session:
        old_fail = AuditLog(
            user_id="old_user",
            username="old",
            action="login",
            resource="api",
            timestamp=datetime.utcnow() - timedelta(hours=48),
            success=False
        )
        session.add(old_fail)
        session.commit()
    
    # Criar falha recente
    audit_logger.log("recent_user", "recent", "login", "api", success=False)
    
    # Buscar últimas 24 horas
    failed = audit_logger.get_failed_attempts(hours=24)
    
    assert len(failed) == 1
    assert failed[0]['username'] == "recent"


def test_get_failed_attempts_limit(audit_logger):
    """Limitar número de resultados"""
    # Criar 10 falhas
    for i in range(10):
        audit_logger.log(f"user_{i}", "test", "action", "resource", success=False)
    
    # Buscar apenas 5
    failed = audit_logger.get_failed_attempts(hours=24, limit=5)
    
    assert len(failed) == 5


# ============================================================================
# Tests - Get PII Accesses (Privacy Tracking)
# ============================================================================

def test_get_pii_accesses_empty(audit_logger):
    """Sem acessos PII deve retornar lista vazia"""
    pii_access = audit_logger.get_pii_accesses(days=30)
    assert pii_access == []


def test_get_pii_accesses_with_view_pii(audit_logger):
    """Retorna acessos a dados sensíveis"""
    # Criar acessos PII - recursos devem casar com padrões (%customer%, %email%, etc)
    audit_logger.log("user1", "test", "view_pii", "customer_profile", success=True)  # casa com %customer%
    audit_logger.log("user2", "test", "read_data", "stock_prices", success=True)  # NÃO casa
    audit_logger.log("user3", "test", "view_pii", "customer_email_data", success=True)  # casa com %customer% e %email%
    
    pii_accesses = audit_logger.get_pii_accesses(days=30)
    
    assert len(pii_accesses) == 2  # customer_profile e customer_email_data
    # Verificar que os recursos casam com padrões PII
    assert all('customer' in log['resource'] or 'email' in log['resource'] for log in pii_accesses)


# ============================================================================
# Tests - Delete Old Logs (LGPD Art. 16)
# ============================================================================

def test_delete_old_logs_empty(audit_logger):
    """Sem logs antigos deve retornar 0"""
    deleted = audit_logger.delete_old_logs(retention_days=730)
    assert deleted == 0


def test_delete_old_logs_retention_policy(audit_logger):
    """Deleta logs com mais de N dias"""
    # Criar log antigo (3 anos = 1095 dias)
    with audit_logger.session_scope() as session:
        old_log = AuditLog(
            user_id="old_user",
            username="old",
            action="old_action",
            resource="test",
            timestamp=datetime.utcnow() - timedelta(days=1095),
            success=True
        )
        session.add(old_log)
        session.commit()
    
    # Criar log recente
    audit_logger.log("recent_user", "recent", "action", "test", True)
    
    # Deletar logs > 730 dias
    deleted = audit_logger.delete_old_logs(retention_days=730)
    
    assert deleted == 1
    
    # Verificar que log recente ainda existe
    with audit_logger.session_scope() as session:
        remaining = session.query(AuditLog).count()
        assert remaining == 1
        recent_log = session.query(AuditLog).first()
        assert recent_log.username == "recent"


def test_delete_old_logs_lgpd_compliance(audit_logger):
    """2 anos (730 dias) é o padrão LGPD"""
    # Criar log com 731 dias (além do limite LGPD)
    with audit_logger.session_scope() as session:
        expired_log = AuditLog(
            user_id="expired",
            username="expired",
            action="action",
            resource="test",
            timestamp=datetime.utcnow() - timedelta(days=731),
            success=True
        )
        session.add(expired_log)
        session.commit()
    
    deleted = audit_logger.delete_old_logs(retention_days=730)
    
    assert deleted == 1


# ============================================================================
# Tests - AuditLog Model
# ============================================================================

def test_audit_log_to_dict():
    """Testa serialização do modelo para dict"""
    log = AuditLog(
        user_id="test_user",
        username="test",
        action="test_action",
        resource="test_resource",
        timestamp=datetime(2026, 2, 13, 10, 30, 0),
        ip_address="192.168.1.1",
        user_agent="Test Agent",
        success=True,
        error_message=None,
        details={"key": "value"}
    )
    
    log_dict = log.to_dict()
    
    assert log_dict["user_id"] == "test_user"
    assert log_dict["username"] == "test"
    assert log_dict["action"] == "test_action"
    assert log_dict["resource"] == "test_resource"
    assert log_dict["ip_address"] == "192.168.1.1"
    assert log_dict["success"] is True
    assert log_dict["details"] == {"key": "value"}
    assert "timestamp" in log_dict


# ============================================================================
# Tests - Context Manager (Thread Safety)
# ============================================================================

def test_session_scope_commit(audit_logger):
    """Context manager deve fazer commit automaticamente"""
    with audit_logger.session_scope() as session:
        log = AuditLog(
            user_id="context_test",
            username="test",
            action="action",
            resource="resource",
            success=True
        )
        session.add(log)
    
    # Verificar que foi commitado
    with audit_logger.session_scope() as session:
        saved_log = session.query(AuditLog).filter_by(user_id="context_test").first()
        assert saved_log is not None


def test_session_scope_rollback_on_exception(audit_logger):
    """Context manager deve fazer rollback em caso de exception"""
    try:
        with audit_logger.session_scope() as session:
            log = AuditLog(
                user_id="rollback_test",
                username="test",
                action="action",
                resource="resource",
                success=True
            )
            session.add(log)
            raise Exception("Test exception")
    except Exception:
        pass
    
    # Verificar que NÃO foi salvo (rollback)
    with audit_logger.session_scope() as session:
        saved_log = session.query(AuditLog).filter_by(user_id="rollback_test").first()
        assert saved_log is None


# ============================================================================
# Tests - Singleton Pattern
# ============================================================================

def test_singleton_pattern():
    """get_audit_logger() deve retornar sempre a mesma instância"""
    logger1 = get_audit_logger("sqlite:///:memory:")
    logger2 = get_audit_logger("sqlite:///:memory:")
    
    assert logger1 is logger2


# ============================================================================
# Test Summary
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=src.security.audit_logger", "--cov-report=term-missing"])
