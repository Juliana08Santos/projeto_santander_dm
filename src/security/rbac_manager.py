"""
RBAC Manager - Controle de Acesso Baseado em Roles
==================================================

Este módulo implementa um sistema completo de RBAC (Role-Based Access Control)
para gestão de permissões de usuários em diferentes camadas de dados.

Roles definidos:
- admin: Acesso total ao sistema
- data_engineer: Read/write em bronze, silver e gold
- analyst: Read-only em silver e gold
- viewer: Read-only apenas em gold

Implementa conformidade com LGPD através de auditoria completa.

Exemplos:
    >>> from src.security.rbac_manager import RBACManager, User, Role, Permission
    >>> rbac = RBACManager()
    >>> user = User(id="123", username="maria", role=Role.ANALYST)
    >>> can_delete = rbac.check_permission(user, Permission.DELETE_DATA)
    >>> print(can_delete)  # False
"""

from enum import Enum
from typing import List, Dict, Optional
from dataclasses import dataclass
import logging

# Logger estruturado
logger = logging.getLogger(__name__)


class Role(Enum):
    """
    Roles (papéis) disponíveis no sistema.
    
    Hierarquia de acesso (do maior para o menor):
    ADMIN > DATA_ENGINEER > ANALYST > VIEWER
    """
    ADMIN = "admin"
    DATA_ENGINEER = "data_engineer"
    ANALYST = "analyst"
    VIEWER = "viewer"


class Permission(Enum):
    """
    Permissões granulares do sistema.
    
    Cada permissão representa uma ação específica que pode ser
    executada sobre os dados nas diferentes camadas (Bronze/Silver/Gold).
    """
    # Permissões Bronze Layer
    READ_BRONZE = "read_bronze"
    WRITE_BRONZE = "write_bronze"
    
    # Permissões Silver Layer
    READ_SILVER = "read_silver"
    WRITE_SILVER = "write_silver"
    
    # Permissões Gold Layer
    READ_GOLD = "read_gold"
    WRITE_GOLD = "write_gold"
    
    # Permissões especiais
    DELETE_DATA = "delete_data"
    VIEW_PII = "view_pii"  # Dados pessoalmente identificáveis (LGPD)
    MANAGE_USERS = "manage_users"
    VIEW_AUDIT_LOGS = "view_audit_logs"


@dataclass
class User:
    """
    Modelo de usuário do sistema.
    
    Atributos:
        id: Identificador único do usuário
        username: Nome de usuário para login
        role: Role atribuído ao usuário
        email: Email do usuário (opcional)
        ip_address: IP da última conexão (para auditoria)
    """
    id: str
    username: str
    role: Role
    email: Optional[str] = None
    ip_address: Optional[str] = None
    
    def __str__(self) -> str:
        return f"User({self.username}, role={self.role.value})"


class RBACManager:
    """
    Gerenciador central de RBAC (Role-Based Access Control).
    
    Responsável por:
    - Mapear roles para permissões
    - Verificar permissões de usuários
    - Validar acessos antes de operações críticas
    
    Thread-safe e stateless (pode ser usado como singleton).
    
    Exemplos:
        >>> rbac = RBACManager()
        >>> user = User(id="1", username="admin", role=Role.ADMIN)
        >>> rbac.check_permission(user, Permission.DELETE_DATA)
        True
        
        >>> analyst = User(id="2", username="maria", role=Role.ANALYST)
        >>> rbac.check_permission(analyst, Permission.DELETE_DATA)
        False
    """
    
    # Mapeamento estático de Roles → Permissões
    # Este dicionário define TODAS as regras de acesso do sistema
    ROLE_PERMISSIONS: Dict[Role, List[Permission]] = {
        Role.ADMIN: [
            # Admin tem acesso total (todas as permissões)
            Permission.READ_BRONZE,
            Permission.WRITE_BRONZE,
            Permission.READ_SILVER,
            Permission.WRITE_SILVER,
            Permission.READ_GOLD,
            Permission.WRITE_GOLD,
            Permission.DELETE_DATA,
            Permission.VIEW_PII,
            Permission.MANAGE_USERS,
            Permission.VIEW_AUDIT_LOGS,
        ],
        Role.DATA_ENGINEER: [
            # Engenheiro de dados: leitura de bronze, escrita em silver/gold
            Permission.READ_BRONZE,
            Permission.READ_SILVER,
            Permission.WRITE_SILVER,
            Permission.READ_GOLD,
            Permission.WRITE_GOLD,
            Permission.VIEW_PII,  # Necessário para processar dados sensíveis
        ],
        Role.ANALYST: [
            # Analista: apenas leitura em silver e gold (dados processados)
            Permission.READ_SILVER,
            Permission.READ_GOLD,
        ],
        Role.VIEWER: [
            # Visualizador: apenas leitura em gold (dados públicos/agregados)
            Permission.READ_GOLD,
        ],
    }
    
    def check_permission(
        self, 
        user: User, 
        required_permission: Permission
    ) -> bool:
        """
        Verifica se o usuário tem uma permissão específica.
        
        Argumentos:
            user: Usuário a ser verificado
            required_permission: Permissão necessária para a operação
            
        Retorna:
            True se o usuário tem a permissão, False caso contrário
            
        Lanca:
            ValueError: Se o role do usuário não estiver mapeado
            
        Exemplos:
            >>> user = User(id="1", username="analyst", role=Role.ANALYST)
            >>> rbac = RBACManager()
            >>> rbac.check_permission(user, Permission.READ_GOLD)
            True
            >>> rbac.check_permission(user, Permission.DELETE_DATA)
            False
        """
        if user.role not in self.ROLE_PERMISSIONS:
            logger.error(f"Role não mapeado: {user.role}")
            raise ValueError(f"Role {user.role} não possui mapeamento de permissões")
        
        user_permissions = self.ROLE_PERMISSIONS[user.role]
        has_permission = required_permission in user_permissions
        
        # Registrar para auditoria
        logger.info(
            f"Permission check: user={user.username}, "
            f"role={user.role.value}, "
            f"permission={required_permission.value}, "
            f"granted={has_permission}"
        )
        
        return has_permission
    
    def get_user_permissions(self, user: User) -> List[Permission]:
        """
        Retorna todas as permissões de um usuário.
        
        Argumentos:
            user: Usuário a ser consultado
            
        Retorna:
            Lista de todas as permissões do usuário
            
        Exemplos:
            >>> user = User(id="1", username="viewer", role=Role.VIEWER)
            >>> rbac = RBACManager()
            >>> perms = rbac.get_user_permissions(user)
            >>> print([p.value for p in perms])
            ['read_gold']
        """
        return self.ROLE_PERMISSIONS.get(user.role, [])
    
    def has_any_permission(
        self, 
        user: User, 
        permissions: List[Permission]
    ) -> bool:
        """
        Verifica se o usuário tem QUALQUER uma das permissões listadas.
        
        Útil para validar acesso quando múltiplas permissões são aceitas.
        
        Argumentos:
            user: Usuário a ser verificado
            permissions: Lista de permissões aceitas
            
        Retorna:
            True se o usuário tem pelo menos uma das permissões
            
        Exemplos:
            >>> user = User(id="1", username="analyst", role=Role.ANALYST)
            >>> rbac = RBACManager()
            >>> rbac.has_any_permission(
            ...     user, 
            ...     [Permission.READ_SILVER, Permission.WRITE_SILVER]
            ... )
            True  # Analyst tem read_silver
        """
        return any(self.check_permission(user, perm) for perm in permissions)
    
    def has_all_permissions(
        self, 
        user: User, 
        permissions: List[Permission]
    ) -> bool:
        """
        Verifica se o usuário tem TODAS as permissões listadas.
        
        Útil para operações que requerem múltiplas permissões simultaneamente.
        
        Argumentos:
            user: Usuário a ser verificado
            permissions: Lista de permissões necessárias
            
        Retorna:
            True se o usuário tem todas as permissões
            
        Exemplos:
            >>> user = User(id="1", username="admin", role=Role.ADMIN)
            >>> rbac = RBACManager()
            >>> rbac.has_all_permissions(
            ...     user,
            ...     [Permission.READ_GOLD, Permission.DELETE_DATA]
            ... )
            True  # Admin tem ambas
        """
        return all(self.check_permission(user, perm) for perm in permissions)
    
    def can_access_layer(self, user: User, layer: str) -> bool:
        """
        Verifica se o usuário pode acessar uma camada específica (bronze/silver/gold).
        
        Argumentos:
            user: Usuário a ser verificado
            layer: Nome da camada ('bronze', 'silver', 'gold')
            
        Retorna:
            True se o usuário pode acessar (ler) a camada
            
        Lanca:
            ValueError: Se a camada não for válida
            
        Exemplos:
            >>> user = User(id="1", username="analyst", role=Role.ANALYST)
            >>> rbac = RBACManager()
            >>> rbac.can_access_layer(user, "silver")
            True
            >>> rbac.can_access_layer(user, "bronze")
            False
        """
        layer = layer.lower()
        
        # Mapeia camada → permissão de leitura
        layer_permissions = {
            "bronze": Permission.READ_BRONZE,
            "silver": Permission.READ_SILVER,
            "gold": Permission.READ_GOLD,
        }
        
        if layer not in layer_permissions:
            raise ValueError(f"Camada inválida: {layer}. Use: bronze, silver ou gold")
        
        return self.check_permission(user, layer_permissions[layer])
    
    def get_accessible_layers(self, user: User) -> List[str]:
        """
        Retorna lista de camadas que o usuário pode acessar.
        
        Argumentos:
            user: Usuário a ser consultado
            
        Retorna:
            Lista de nomes de camadas acessíveis
            
        Exemplos:
            >>> user = User(id="1", username="engineer", role=Role.DATA_ENGINEER)
            >>> rbac = RBACManager()
            >>> rbac.get_accessible_layers(user)
            ['bronze', 'silver', 'gold']
        """
        layers = []
        if self.can_access_layer(user, "bronze"):
            layers.append("bronze")
        if self.can_access_layer(user, "silver"):
            layers.append("silver")
        if self.can_access_layer(user, "gold"):
            layers.append("gold")
        return layers


# Singleton global (opcional - pode ser instanciado diretamente)
_rbac_manager_instance: Optional[RBACManager] = None


def get_rbac_manager() -> RBACManager:
    """
    Retorna instância singleton do RBACManager.
    
    Útil para manter consistência em toda a aplicação.
    
    Retorna:
        Instância única de RBACManager
        
    Exemplos:
        >>> rbac = get_rbac_manager()
        >>> rbac2 = get_rbac_manager()
        >>> rbac is rbac2
        True
    """
    global _rbac_manager_instance
    if _rbac_manager_instance is None:
        _rbac_manager_instance = RBACManager()
        logger.info("RBACManager singleton criado")
    return _rbac_manager_instance
