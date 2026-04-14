"""
Módulo de Segurança Avançada
Implementa recursos adicionais de segurança para o pipeline

Requisito 5: Segurança de Dados
"""

import hashlib
import hmac
import secrets
from typing import Dict, Optional
from datetime import datetime, timedelta
import jwt


class TokenManager:
    """Gerenciador de tokens JWT para autenticação"""
    
    def __init__(self, secret_key: Optional[str] = None):
        self.secret_key = secret_key or secrets.token_urlsafe(32)
    
    def generate_token(self, user_id: str, expires_in_hours: int = 24) -> str:
        """Gera token JWT"""
        payload = {
            'user_id': user_id,
            'exp': datetime.utcnow() + timedelta(hours=expires_in_hours),
            'iat': datetime.utcnow()
        }
        return jwt.encode(payload, self.secret_key, algorithm='HS256')
    
    def verify_token(self, token: str) -> Optional[Dict]:
        """Verifica e decodifica token JWT"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=['HS256'])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None


class DataIntegrityChecker:
    """Verificador de integridade de dados com HMAC"""
    
    def __init__(self, secret_key: str):
        self.secret_key = secret_key.encode()
    
    def generate_signature(self, data: str) -> str:
        """Gera assinatura HMAC-SHA256"""
        return hmac.new(
            self.secret_key,
            data.encode(),
            hashlib.sha256
        ).hexdigest()
    
    def verify_signature(self, data: str, signature: str) -> bool:
        """Verifica assinatura"""
        expected = self.generate_signature(data)
        return hmac.compare_digest(expected, signature)


class RateLimiter:
    """Limitador de taxa de requisições"""
    
    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: Dict[str, list] = {}
    
    def is_allowed(self, client_id: str) -> bool:
        """Verifica se cliente pode fazer requisição"""
        now = datetime.now()
        
        if client_id not in self.requests:
            self.requests[client_id] = []
        
        # Remover requisições antigas
        cutoff = now - timedelta(seconds=self.window_seconds)
        self.requests[client_id] = [
            req_time for req_time in self.requests[client_id]
            if req_time > cutoff
        ]
        
        # Verifica limite
        if len(self.requests[client_id]) < self.max_requests:
            self.requests[client_id].append(now)
            return True
        
        return False


def generate_api_key(length: int = 32) -> str:
    """Gera chave API segura"""
    return secrets.token_urlsafe(length)


def hash_password(password: str) -> str:
    """Hash de senha com SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()


if __name__ == "__main__":
    print(" Módulo de Segurança Avançada")
    print("Requisito 5: Segurança de Dados\n")
    
    # Testare token Manager
    tm = TokenManager()
    token = tm.generate_token("user123")
    print(f"[OK] Token JWT gerado: {token[:50]}...")
    
    payload = tm.verify_token(token)
    print(f"[OK] Token verificado: {payload}\n")
    
    # Testare dados Integrity
    di = DataIntegrityChecker("secret-key-123")
    data = "dados sensíveis"
    sig = di.generate_signature(data)
    print(f"[OK] Assinatura HMAC: {sig}")
    print(f"[OK] Verificação: {di.verify_signature(data, sig)}\n")
    
    # Testare Rate Limiter
    rl = RateLimiter(max_requests=5, window_seconds=10)
    print("[OK] Rate Limiter:")
    for i in range(7):
        allowed = rl.is_allowed("client1")
        status = " Permitido" if allowed else " Bloqueado"
        print(f"  Requisição {i+1}: {status}")
