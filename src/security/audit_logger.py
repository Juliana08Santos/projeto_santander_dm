"""
Audit Logger - Sistema de Auditoria LGPD Compliant
==================================================

Este módulo implementa um sistema robusto de auditoria para conformidade com LGPD.

Features:
- Registra TODAS as operações (SELECT, INSERT, UPDATE, DELETE)
- Armazena em PostgreSQL com retenção de 2 anos
- Captura: usuário, ação, recurso, timestamp, IP, user-agent
- Permite consultas para relatórios LGPD
- Thread-safe (usa SQLAlchemy)

Exemplos:
    >>> from src.security.audit_logger import AuditLogger
    >>> logger = AuditLogger("postgresql://localhost:5432/compliance")
    >>> logger.log(
    ...     user_id="usr_123",
    ...     username="maria.silva",
    ...     action="SELECT",
    ...     resource="silver.stock_prices",
    ...     success=True,
    ...     ip_address="192.168.1.100",
    ...     details={"rows_returned": 1500}
    ... )
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any
from sqlalchemy import (
    create_engine,
    Column,
    String,
    DateTime,
    Integer,
    Boolean,
    Index,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager
import json
import logging

# Logger estruturado
logger = logging.getLogger(__name__)

# Base para modelos SQLAlchemy
Base = declarative_base()


class AuditLog(Base):
    """
    Modelo SQLAlchemy para tabela de auditoria.
    
    Esta tabela armazena TODOS os acessos e operações no sistema para
    conformidade com LGPD (Lei Geral de Proteção de Dados).
    
    Retenção: 2 anos (730 dias) conforme Art. 16 da LGPD
    
    Atributos:
        id: ID sequencial único do log
        user_id: ID do usuário que executou a ação
        username: Nome do usuário (para facilitar queries)
        action: Tipo de ação (SELECT, INSERT, UPDATE, DELETE, LOGIN, LOGOUT)
        resource: Recurso acessado (tabela, arquivo, endpoint)
        timestamp: Data/hora UTC da ação
        ip_address: IP de origem da requisição
        user_agent: User-agent do browser/client
        success: Se a operação foi autorizada e completada
        error_message: Mensagem de erro se success=False
        details: JSON com informações adicionais (ex: rows_affected, query_params)
    """
    
    __tablename__ = "audit_logs"
    __table_args__ = (
        # Índices para queries rápidas
        Index("idx_user_id", "user_id"),
        Index("idx_username", "username"),
        Index("idx_timestamp", "timestamp"),
        Index("idx_action", "action"),
        Index("idx_success", "success"),
    )
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(100), nullable=False, index=True)
    username = Column(String(100), nullable=False, index=True)
    action = Column(String(50), nullable=False, index=True)
    resource = Column(String(500), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    ip_address = Column(String(45))  # IPv4: 15 chars, IPv6: 45 chars
    user_agent = Column(String(1000))
    success = Column(Boolean, nullable=False, default=True)
    error_message = Column(String(2000))
    details = Column(String(5000))  # JSON serializado
    
    def __repr__(self) -> str:
        return (
            f"<AuditLog(id={self.id}, user={self.username}, "
            f"action={self.action}, resource={self.resource}, "
            f"timestamp={self.timestamp}, success={self.success})>"
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Converte log para dicionário (útil para APIs)"""
        # Parse details if it's a JSON string, otherwise keep as-is
        if self.details:
            if isinstance(self.details, str):
                try:
                    details_parsed = json.loads(self.details)
                except (json.JSONDecodeError, TypeError):
                    details_parsed = self.details
            else:
                details_parsed = self.details
        else:
            details_parsed = None
            
        return {
            "id": self.id,
            "user_id": self.user_id,
            "username": self.username,
            "action": self.action,
            "resource": self.resource,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "ip_address": self.ip_address,
            "user_agent": self.user_agent,
            "success": self.success,
            "error_message": self.error_message,
            "details": details_parsed,
        }


class AuditLogger:
    """
    Logger de auditoria thread-safe para compliance LGPD.
    
    Registra todas as operações relevantes em banco de dados PostgreSQL
    para permitir rastreabilidade e investigação de incidentes.
    
    Thread-safe: usa sessões SQLAlchemy com context managers.
    
    Exemplos:
        >>> # Inicializar logger
        >>> audit = AuditLogger("postgresql://user:pass@localhost:5432/db")
        
        >>> # Registrar acesso bem-sucedido
        >>> audit.log(
        ...     user_id="usr_456",
        ...     username="joao.santos",
        ...     action="SELECT",
        ...     resource="silver.customer_data",
        ...     success=True,
        ...     ip_address="10.0.0.50",
        ...     details={"rows_returned": 100, "filters": {"date": "2026-02-13"}}
        ... )
        
        >>> # Registrar tentativa de acesso negada
        >>> audit.log(
        ...     user_id="usr_789",
        ...     username="maria.oliveira",
        ...     action="DELETE",
        ...     resource="gold.reports",
        ...     success=False,
        ...     error_message="Permission denied: user lacks DELETE_DATA permission"
        ... )
    """
    
    def __init__(self, database_url: str):
        """
        Inicializa o AuditLogger.
        
        Args:
            database_url: URL de conexão ao PostgreSQL
                         Formato: postgresql://user:password@host:port/database
                         Exemplo: postgresql://admin:secret@localhost:5432/compliance
        
        Raises:
            Exception: Se não conseguir conectar ao banco
        """
        self.database_url = database_url
        
        # Configurar engine baseado no tipo de banco
        engine_kwargs = {
            'pool_pre_ping': True,  # Verifica conexão antes de usar
            'echo': False,  # Não logar SQL queries (alterar para True em debug)
        }
        
        # SQLite não suporta pool_size e max_overflow
        if not database_url.startswith('sqlite'):
            engine_kwargs['pool_size'] = 5
            engine_kwargs['max_overflow'] = 10
        
        # Criar engine SQLAlchemy
        self.engine = create_engine(database_url, **engine_kwargs)
        
        # Criar tabelas se não existirem
        Base.metadata.create_all(self.engine)
        
        # Session factory
        self.Session = sessionmaker(bind=self.engine)
        
        logger.info(f"AuditLogger inicializado: {database_url}")
    
    @contextmanager
    def session_scope(self) -> Session:
        """
        Context manager para sessões SQLAlchemy (thread-safe).
        
        Garante que a sessão seja fechada mesmo em caso de exceção.
        
        Yields:
            Session SQLAlchemy ativa
            
        Exemplos:
            >>> with self.session_scope() as session:
            ...     log = AuditLog(user_id="123", ...)
            ...     session.add(log)
            ...     session.commit()
        """
        session = self.Session()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Erro ao gravar audit log: {e}")
            raise
        finally:
            session.close()
    
    def log(
        self,
        user_id: str,
        username: str,
        action: str,
        resource: str,
        success: bool = True,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        error_message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> int:
        """
        Registra uma ação no log de auditoria.
        
        Args:
            user_id: Identificador único do usuário
            username: Nome do usuário (para queries rápidas)
            action: Tipo de ação (SELECT, INSERT, UPDATE, DELETE, LOGIN, etc)
            resource: Recurso acessado (ex: "silver.stock_prices", "/api/v1/data")
            success: Se a ação foi autorizada e completada
            ip_address: IP de origem da requisição
            user_agent: User-agent do cliente (browser, API client, etc)
            error_message: Mensagem de erro se success=False
            details: Dicionário com informações adicionais (será serializado em JSON)
            
        Returns:
            ID do log criado
            
        Raises:
            Exception: Se não conseguir gravar no banco
            
        Exemplos:
            >>> audit = AuditLogger("postgresql://localhost/db")
            >>> log_id = audit.log(
            ...     user_id="usr_123",
            ...     username="admin",
            ...     action="DELETE",
            ...     resource="bronze.raw_data",
            ...     success=True,
            ...     ip_address="192.168.1.1",
            ...     details={"rows_deleted": 5000}
            ... )
            >>> print(f"Log criado com ID: {log_id}")
        """
        # Serializar details para JSON
        details_json = json.dumps(details) if details else None
        
        # Criar entry de log
        log_entry = AuditLog(
            user_id=user_id,
            username=username,
            action=action.upper(),
            resource=resource,
            timestamp=datetime.utcnow(),
            ip_address=ip_address,
            user_agent=user_agent,
            success=success,
            error_message=error_message,
            details=details_json,
        )
        
        # Gravar no banco (thread-safe)
        with self.session_scope() as session:
            session.add(log_entry)
            session.flush()  # Para obter o ID
            log_id = log_entry.id
        
        # Log local para debug
        status = "SUCCESS" if success else "DENIED"
        logger.info(
            f"Audit log criado: id={log_id}, user={username}, "
            f"action={action}, resource={resource}, status={status}"
        )
        
        return log_id
    
    def get_user_activity(
        self, 
        user_id: str, 
        days: int = 30,
        action_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Retorna atividades de um usuário (relatório LGPD Art. 18).
        
        Permite que o usuário solicite acesso a todos os seus dados/acessos.
        
        Args:
            user_id: ID do usuário
            days: Últimos N dias (default: 30)
            action_filter: Filtrar por tipo de ação (opcional)
            
        Returns:
            Lista de dicionários com logs de atividade
            
        Exemplos:
            >>> audit = AuditLogger("postgresql://localhost/db")
            >>> activities = audit.get_user_activity("usr_123", days=7)
            >>> print(f"Usuário teve {len(activities)} atividades nos últimos 7 dias")
            >>> 
            >>> # Filtrar apenas DELETES
            >>> deletes = audit.get_user_activity("usr_123", days=30, action_filter="DELETE")
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        with self.session_scope() as session:
            query = session.query(AuditLog).filter(
                AuditLog.user_id == user_id,
                AuditLog.timestamp >= cutoff_date
            )
            
            # Aplicar filtro de ação se fornecido
            if action_filter:
                query = query.filter(AuditLog.action == action_filter.upper())
            
            # Ordenar por data (mais recente primeiro)
            query = query.order_by(AuditLog.timestamp.desc())
            
            logs = query.all()
            
            # Converter para dict DENTRO do context manager para evitar DetachedInstanceError
            return [log.to_dict() for log in logs]
    
    def get_failed_attempts(
        self, 
        hours: int = 24,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Retorna tentativas de acesso negadas (para alertas de segurança).
        
        Args:
            hours: Últimas N horas
            limit: Máximo de resultados
            
        Returns:
            Lista de logs de acessos negados
            
        Exemplos:
            >>> audit = AuditLogger("postgresql://localhost/db")
            >>> failed = audit.get_failed_attempts(hours=1)
            >>> if len(failed) > 10:
            ...     print("ALERTA: Múltiplas tentativas de acesso negadas!")
        """
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        with self.session_scope() as session:
            logs = session.query(AuditLog).filter(
                AuditLog.success == False,
                AuditLog.timestamp >= cutoff_time
            ).order_by(
                AuditLog.timestamp.desc()
            ).limit(limit).all()
            
            # Converter para dict DENTRO do context manager
            return [log.to_dict() for log in logs]
    
    def get_pii_accesses(
        self, 
        days: int = 30
    ) -> List[Dict[str, Any]]:
        """
        Retorna todos os acessos a dados PII (Personally Identifiable Information).
        
        Importante para auditorias LGPD - rastreia quem acessou dados sensíveis.
        
        Args:
            days: Últimos N dias
            
        Returns:
            Lista de logs de acesso a PII
            
        Exemplos:
            >>> audit = AuditLogger("postgresql://localhost/db")
            >>> pii_logs = audit.get_pii_accesses(days=7)
            >>> print(f"{len(pii_logs)} acessos a dados sensíveis na última semana")
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # Recursos que contêm PII (ajustar conforme seu sistema)
        pii_resources = [
            "%customer%",
            "%cpf%",
            "%email%",
            "%phone%",
            "%address%",
        ]
        
        with self.session_scope() as session:
            query = session.query(AuditLog).filter(
                AuditLog.timestamp >= cutoff_date
            )
            
            # Filtrar por recursos PII (usando LIKE)
            from sqlalchemy import or_
            filters = [AuditLog.resource.like(pattern) for pattern in pii_resources]
            query = query.filter(or_(*filters))
            
            logs = query.order_by(AuditLog.timestamp.desc()).all()
            
            # Converter para dict DENTRO do context manager
            return [log.to_dict() for log in logs]
    
    def delete_old_logs(self, retention_days: int = 730) -> int:
        """
        Remove logs antigos (execução periódica via cron/Airflow).
        
        LGPD requer retenção mínima de 2 anos (730 dias). Após isso, os dados
        podem ser deletados para minimizar o volume armazenado.
        
        Args:
            retention_days: Dias de retenção (default: 730 = 2 anos)
            
        Returns:
            Número de logs deletados
            
        Exemplos:
            >>> audit = AuditLogger("postgresql://localhost/db")
            >>> deleted = audit.delete_old_logs(retention_days=730)
            >>> print(f"{deleted} logs antigos removidos")
        """
        cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
        
        with self.session_scope() as session:
            deleted_count = session.query(AuditLog).filter(
                AuditLog.timestamp < cutoff_date
            ).delete()
        
        logger.info(f"Deletados {deleted_count} audit logs com mais de {retention_days} dias")
        return deleted_count


# Singleton global (opcional)
_audit_logger_instance: Optional[AuditLogger] = None


def get_audit_logger(database_url: Optional[str] = None) -> AuditLogger:
    """
    Retorna instância singleton do AuditLogger.
    
    Args:
        database_url: URL do PostgreSQL (apenas na primeira chamada)
        
    Returns:
        Instância única de AuditLogger
        
    Raises:
        ValueError: Se database_url não for fornecido na primeira chamada
        
    Exemplos:
        >>> audit = get_audit_logger("postgresql://localhost:5432/compliance")
        >>> audit2 = get_audit_logger()  # Reutiliza a mesma instância
        >>> audit is audit2
        True
    """
    global _audit_logger_instance
    
    if _audit_logger_instance is None:
        if database_url is None:
            raise ValueError("database_url é obrigatório na primeira chamada")
        _audit_logger_instance = AuditLogger(database_url)
        logger.info("AuditLogger singleton criado")
    
    return _audit_logger_instance
