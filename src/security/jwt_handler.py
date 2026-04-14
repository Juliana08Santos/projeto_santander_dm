"""
JWT Handler - Geração e Validação de Tokens JWT
==============================================

Este módulo gerencia tokens JWT (JSON Web Tokens) para autenticação stateless.

Features:
- Geração de access tokens
- Validação e decodificação
- Refresh tokens (opcional)
- Integração com RBAC (role no payload)

Exemplos:
    >>> from src.security.jwt_handler import create_access_token, decode_access_token
    >>> 
    >>> # Criar token após login
    >>> token = create_access_token(
    ...     user_id="usr_123",
    ...     username="maria.silva",
    ...     role="analyst"
    ... )
    >>> 
    >>> # Validar token em request
    >>> payload = decode_access_token(token)
    >>> print(payload["username"])  # "maria.silva"
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import jwt
import os
import logging

# Registrarger estruturado
logger = logging.getLogger(__name__)

# Configurações JWT (via environment variables)
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRATION_MINUTES = int(os.getenv("JWT_EXPIRATION_MINUTES", "60"))


class JWTHandler:
    """
    Handler para operações com JWT (JSON Web Tokens).
    
    Gerencia criação e validação de tokens para autenticação stateless.
    
    Exemplos:
        >>> jwt_handler = JWTHandler(secret_key="my-secret", algorithm="HS256")
        >>> token = jwt_handler.create_token({"user_id": "123", "role": "admin"})
        >>> payload = jwt_handler.decode_token(token)
    """
    
    def __init__(
        self,
        secret_key: str = JWT_SECRET_KEY,
        algorithm: str = JWT_ALGORITHM,
        expiration_minutes: int = JWT_EXPIRATION_MINUTES,
    ):
        """
        Inicializa JWTHandler.
        
        Argumentos:
            secret_key: Chave secreta para assinar tokens (MUDE EM PRODUÇÃO!)
            algorithm: Algoritmo de assinatura (HS256, RS256, etc)
            expiration_minutes: Tempo de expiração dos tokens
        """
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.expiration_minutes = expiration_minutes
        
        # aviso se usando secret chave padrão
        if secret_key == "your-secret-key-change-in-production":
            logger.warning(
                "ATENCAO: Usando secret key padrao. Defina JWT_SECRET_KEY em producao."
            )
    
    def create_token(
        self,
        payload: Dict[str, Any],
        expires_delta: Optional[timedelta] = None,
    ) -> str:
        """
        Cria um token JWT assinado.
        
        Argumentos:
            payload: Dados a serem incluídos no token (ex: user_id, role)
            expires_delta: Tempo até expiração (opcional, usa default se None)
            
        Retorna:
            Token JWT assinado (string)
            
        Exemplos:
            >>> jwt_handler = JWTHandler()
            >>> token = jwt_handler.create_token({"user_id": "123", "role": "admin"})
            >>> print(token[:20])  # 'eyJhbGciOiJIUzI1NiI...'
        """
        # Copiar payload para não modificar original
        to_encode = payload.copy()
        
        # Calcular timestamp de expiração
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=self.expiration_minutes)
        
        # Adicionar claims padrão JWT
        to_encode.update({
            "exp": expire,  # Expiration time
            "iat": datetime.utcnow(),  # Issued at
            "nbf": datetime.utcnow(),  # Not before
        })
        
        # Gerar token
        encoded_jwt = jwt.encode(
            to_encode,
            self.secret_key,
            algorithm=self.algorithm
        )
        
        logger.info(f"Token JWT criado para user: {payload.get('username', 'unknown')}")
        return encoded_jwt
    
    def decode_token(self, token: str) -> Dict[str, Any]:
        """
        Decodifica e valida um token JWT.
        
        Argumentos:
            token: Token JWT a ser validado
            
        Retorna:
            Payload do token (dicionário)
            
        Lanca:
            jwt.ExpiredSignatureError: Token expirado
            jwt.InvalidTokenError: Token inválido
            
        Exemplos:
            >>> jwt_handler = JWTHandler()
            >>> token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
            >>> try:
            ...     payload = jwt_handler.decode_token(token)
            ...     print(f"User: {payload['username']}")
            ... except jwt.ExpiredSignatureError:
            ...     print("Token expirado")
            ... except jwt.InvalidTokenError:
            ...     print("Token inválido")
        """
        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm]
            )
            logger.debug(f"Token decodificado: user={payload.get('username', 'unknown')}")
            return payload
        except jwt.ExpiredSignatureError:
            logger.warning("Token expirado")
            raise
        except jwt.InvalidTokenError as e:
            logger.warning(f"Token inválido: {e}")
            raise


# Funções helper para uso direto (instância singleton)
_jwt_handler_instance = JWTHandler()


def create_access_token(
    user_id: str,
    username: str,
    role: str,
    email: Optional[str] = None,
    expires_minutes: Optional[int] = None,
) -> str:
    """
    Cria um access token JWT (função helper).
    
    Argumentos:
        user_id: ID do usuário
        username: Nome do usuário
        role: Role do usuário (admin, data_engineer, analyst, viewer)
        email: Email do usuário (opcional)
        expires_minutes: Tempo até expiração (usa default se None)
        
    Retorna:
        Token JWT assinado
        
    Exemplos:
        >>> from src.security.jwt_handler import create_access_token
        >>> 
        >>> # After successful login
        >>> token = create_access_token(
        ...     user_id="usr_456",
        ...     username="joao.santos",
        ...     role="data_engineer",
        ...     email="joao@example.com"
        ... )
        >>> 
        >>> # Send token to client
        >>> return {"access_token": token, "token_type": "bearer"}
    """
    payload = {
        "user_id": user_id,
        "username": username,
        "role": role,
    }
    
    if email:
        payload["email"] = email
    
    expires_delta = timedelta(minutes=expires_minutes) if expires_minutes else None
    
    return _jwt_handler_instance.create_token(payload, expires_delta)


def decode_access_token(token: str) -> Dict[str, Any]:
    """
    Decodifica e valida access token JWT (função helper).
    
    Argumentos:
        token: Token JWT a ser validado
        
    Retorna:
        Payload do token com user_id, username, role, etc
        
    Lanca:
        jwt.ExpiredSignatureError: Token expirado
        jwt.InvalidTokenError: Token inválido
        
    Exemplos:
        >>> from src.security.jwt_handler import decode_access_token
        >>> import jwt
        >>> 
        >>> # Em middleware de autenticação
        >>> token = request.headers.get("Authorization").split(" ")[1]  # "Bearer TOKEN"
        >>> 
        >>> try:
        ...     payload = decode_access_token(token)
        ...     user_id = payload["user_id"]
        ...     username = payload["username"]
        ...     role = payload["role"]
        ...     # Criar objeto User e injetar em request.state ou g
        ... except jwt.ExpiredSignatureError:
        ...     return {"error": "Token expirado"}, 401
        ... except jwt.InvalidTokenError:
        ...     return {"error": "Token inválido"}, 401
    """
    return _jwt_handler_instance.decode_token(token)
