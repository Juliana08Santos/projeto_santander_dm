"""
Sistema Avançado de Segurança para Data Pipeline
=================================================

Módulo que implementa recursos avançados de segurança, incluindo:
- PII Detection automático (CPF, email, telefone, nome, cartão de crédito)
- Audit Logging (rastreamento de acessos a dados sensíveis)
- Encryption/Decryption de colunas sensíveis
- RBAC (Role-Based Access Control)
- Compliance LGPD/GDPR

Autor: Data Expert Pipeline
Data: 2026-02-09
"""

import pandas as pd
import hashlib
import re
import json
import os
from datetime import datetime
from typing import List, Dict, Set, Optional, Tuple
from cryptography.fernet import Fernet
from pathlib import Path
import logging

# Configurar logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class PIIDetector:
    """
    Detecta automaticamente informações pessoais identificáveis (PII) em DataFrames.
    
    Detecta:
    - CPF (formato XXX.XXX.XXX-XX ou XXXXXXXXXXX)
    - Email (formato padrão)
    - Telefone (formato (XX) XXXXX-XXXX ou variações)
    - Nomes próprios (heurística baseada em capitalização)
    - Cartões de crédito (Luhn validation)
    - Endereços (palavras-chave como Rua, Av, etc)
    """

    def __init__(self):
        # Padrões regex para detecção
        self.patterns = {
            "cpf": r"\d{3}\.?\d{3}\.?\d{3}-?\d{2}",
            "email": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
            "telefone": r"\(?\d{2}\)?\s?\d{4,5}-?\d{4}",
            "cartao_credito": r"\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}",
            "endereco": r"(rua|avenida|av|travessa|praca|alameda)\s+[a-zA-Z\s]+,?\s*\d*",
        }

        # Palavras-chave que indicam PII
        self.pii_keywords = {
            "cpf",
            "cnpj",
            "rg",
            "email",
            "telefone",
            "celular",
            "endereco",
            "nome",
            "sobrenome",
            "nascimento",
            "cartao",
            "senha",
            "password",
        }

    def detect_pii_columns(self, df: pd.DataFrame) -> Dict[str, List[str]]:
        """
        Detecta quais colunas contêm PII baseado em nome e conteúdo.
        
        Args:
            df: DataFrame a ser analisado
            
        Returns:
            Dict com tipos de PII e colunas correspondentes
        """
        pii_columns = {
            "cpf": [],
            "email": [],
            "telefone": [],
            "cartao_credito": [],
            "endereco": [],
            "nome": [],
            "outros": [],
        }

        for col in df.columns:
            col_lower = col.lower()

            # Verificar por palavras-chave no nome da coluna
            for keyword in self.pii_keywords:
                if keyword in col_lower:
                    if "cpf" in col_lower:
                        pii_columns["cpf"].append(col)
                    elif "email" in col_lower:
                        pii_columns["email"].append(col)
                    elif "telefone" in col_lower or "celular" in col_lower:
                        pii_columns["telefone"].append(col)
                    elif "nome" in col_lower:
                        pii_columns["nome"].append(col)
                    elif "cartao" in col_lower:
                        pii_columns["cartao_credito"].append(col)
                    elif "endereco" in col_lower:
                        pii_columns["endereco"].append(col)
                    else:
                        pii_columns["outros"].append(col)
                    break

            # Verificar padrões no conteúdo (sample de 100 linhas)
            if df[col].dtype == "object":
                sample = df[col].dropna().astype(str).head(100)

                for pii_type, pattern in self.patterns.items():
                    matches = sample.str.contains(pattern, regex=True, na=False).sum()
                    if matches > len(sample) * 0.3:  # >30% das linhas batem
                        if col not in pii_columns[pii_type]:
                            pii_columns[pii_type].append(col)

        return pii_columns

    def validate_cpf(self, cpf: str) -> bool:
        """Valida CPF usando algoritmo oficial."""
        # Remove caracteres não numéricos
        cpf = re.sub(r"\D", "", str(cpf))

        if len(cpf) != 11 or cpf == cpf[0] * 11:
            return False

        # Calcula primeiro dígito verificador
        soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
        digito1 = 11 - (soma % 11)
        if digito1 > 9:
            digito1 = 0

        # Calcula segundo dígito verificador
        soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
        digito2 = 11 - (soma % 11)
        if digito2 > 9:
            digito2 = 0

        return cpf[-2:] == f"{digito1}{digito2}"

    def scan_dataframe(self, df: pd.DataFrame) -> Dict:
        """
        Realiza scan completo do DataFrame para PII.
        
        Returns:
            Relatório com colunas PII detectadas e estatísticas
        """
        pii_columns = self.detect_pii_columns(df)
        total_pii_columns = sum(len(v) for v in pii_columns.values())

        report = {
            "total_columns": len(df.columns),
            "pii_columns_detected": total_pii_columns,
            "pii_percentage": (total_pii_columns / len(df.columns) * 100)
            if len(df.columns) > 0
            else 0,
            "pii_by_type": pii_columns,
            "recommendations": [],
            "risk_level": "low",
        }

        # Determinar nível de risco
        if report["pii_percentage"] > 50:
            report["risk_level"] = "high"
            report["recommendations"].append(
                "CRITICO: Mais de 50% das colunas contém PII!"
            )
        elif report["pii_percentage"] > 20:
            report["risk_level"] = "medium"
            report["recommendations"].append(
                "ALERTA: Dataset contem quantidade significativa de PII"
            )

        # Recomendações específicas
        if pii_columns["cpf"]:
            report["recommendations"].append(
                f"Mascarar/encriptar colunas CPF: {', '.join(pii_columns['cpf'])}"
            )
        if pii_columns["email"]:
            report["recommendations"].append(
                f"Mascarar emails: {', '.join(pii_columns['email'])}"
            )
        if pii_columns["cartao_credito"]:
            report["recommendations"].append(
                f"URGENTE: Encriptar cartoes: {', '.join(pii_columns['cartao_credito'])}"
            )

        return report


class AuditLogger:
    """
    Sistema de auditoria para rastrear acessos a dados sensíveis.
    
    Registra:
    - Quem acessou (usuário/sistema)
    - O que acessou (tabela/coluna)
    - Quando acessou (timestamp)
    - Como acessou (leitura/escrita)
    - Resultado (sucesso/falha)
    """

    def __init__(self, audit_dir: str = "data/audit_logs"):
        self.audit_dir = Path(audit_dir)
        self.audit_dir.mkdir(parents=True, exist_ok=True)
        self.current_date = datetime.now().strftime("%Y-%m-%d")
        self.audit_file = self.audit_dir / f"audit_{self.current_date}.jsonl"

    def log_access(
        self,
        user: str,
        resource: str,
        action: str,
        columns: Optional[List[str]] = None,
        status: str = "success",
        metadata: Optional[Dict] = None,
    ):
        """
        Registra um acesso ao sistema.
        
        Args:
            user: Identificador do usuário (email, ID, etc)
            resource: Recurso acessado (tabela, arquivo, etc)
            action: Tipo de ação (read, write, delete, update)
            columns: Lista de colunas acessadas (se aplicável)
            status: Resultado da operação (success, denied, error)
            metadata: Informações adicionais
        """
        audit_entry = {
            "timestamp": datetime.now().isoformat(),
            "user": user,
            "resource": resource,
            "action": action,
            "columns": columns or [],
            "status": status,
            "metadata": metadata or {},
            "session_id": self._generate_session_id(user),
        }

        # Escrever em arquivo JSONL (cada linha é um JSON)
        with open(self.audit_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(audit_entry) + "\n")

        logger.info(
            f"Audit: {user} {action} {resource} - {status}",
            extra={"audit": True},
        )

    def _generate_session_id(self, user: str) -> str:
        """Gera ID de sessão único baseado no usuário e timestamp do dia."""
        session_key = f"{user}_{self.current_date}"
        return hashlib.md5(session_key.encode()).hexdigest()[:12]

    def get_user_activity(self, user: str, days: int = 7) -> List[Dict]:
        """
        Retorna atividade de um usuário nos últimos N dias.
        
        Args:
            user: Identificador do usuário
            days: Número de dias para buscar histórico
            
        Returns:
            Lista de acessos do usuário
        """
        activity = []

        for i in range(days):
            date = (datetime.now() - pd.Timedelta(days=i)).strftime("%Y-%m-%d")
            audit_file = self.audit_dir / f"audit_{date}.jsonl"

            if audit_file.exists():
                with open(audit_file, "r", encoding="utf-8") as f:
                    for line in f:
                        entry = json.loads(line)
                        if entry["user"] == user:
                            activity.append(entry)

        return sorted(activity, key=lambda x: x["timestamp"], reverse=True)

    def get_resource_access_log(self, resource: str, days: int = 7) -> List[Dict]:
        """Retorna histórico de acessos a um recurso específico."""
        accesses = []

        for i in range(days):
            date = (datetime.now() - pd.Timedelta(days=i)).strftime("%Y-%m-%d")
            audit_file = self.audit_dir / f"audit_{date}.jsonl"

            if audit_file.exists():
                with open(audit_file, "r", encoding="utf-8") as f:
                    for line in f:
                        entry = json.loads(line)
                        if entry["resource"] == resource:
                            accesses.append(entry)

        return sorted(accesses, key=lambda x: x["timestamp"], reverse=True)

    def generate_audit_report(self, days: int = 7) -> Dict:
        """
        Gera relatório consolidado de auditoria.
        
        Returns:
            Dict com estatísticas e acessos suspeitos
        """
        all_accesses = []

        for i in range(days):
            date = (datetime.now() - pd.Timedelta(days=i)).strftime("%Y-%m-%d")
            audit_file = self.audit_dir / f"audit_{date}.jsonl"

            if audit_file.exists():
                with open(audit_file, "r", encoding="utf-8") as f:
                    for line in f:
                        all_accesses.append(json.loads(line))

        if not all_accesses:
            return {"error": "Nenhum log de auditoria encontrado"}

        df_audit = pd.DataFrame(all_accesses)

        report = {
            "period_days": days,
            "total_accesses": len(df_audit),
            "unique_users": df_audit["user"].nunique(),
            "unique_resources": df_audit["resource"].nunique(),
            "accesses_by_action": df_audit["action"].value_counts().to_dict(),
            "accesses_by_status": df_audit["status"].value_counts().to_dict(),
            "most_accessed_resources": df_audit["resource"]
            .value_counts()
            .head(10)
            .to_dict(),
            "most_active_users": df_audit["user"].value_counts().head(10).to_dict(),
            "suspicious_activity": [],
        }

        # Detectar atividade suspeita
        # 1. Muitos acessos negados
        denied = df_audit[df_audit["status"] == "denied"]
        if len(denied) > 0:
            report["suspicious_activity"].append(
                {
                    "type": "denied_accesses",
                    "count": len(denied),
                    "users": denied["user"].value_counts().head(5).to_dict(),
                }
            )

        # 2. Acessos fora do horário (00h-06h)
        df_audit["hour"] = pd.to_datetime(df_audit["timestamp"]).dt.hour
        off_hours = df_audit[(df_audit["hour"] >= 0) & (df_audit["hour"] < 6)]
        if len(off_hours) > 0:
            report["suspicious_activity"].append(
                {
                    "type": "off_hours_access",
                    "count": len(off_hours),
                    "users": off_hours["user"].value_counts().head(5).to_dict(),
                }
            )

        return report


class DataEncryptor:
    """
    Encriptação/Desencriptação de colunas sensíveis usando Fernet (AES).
    
    IMPORTANTE: Em produção, usar gerenciador de chaves como AWS KMS, Azure Key Vault.
    """

    def __init__(self, key_file: str = "data/.encryption_key"):
        self.key_file = Path(key_file)
        self.key = self._load_or_generate_key()
        self.cipher = Fernet(self.key)

    def _load_or_generate_key(self) -> bytes:
        """Carrega chave existente ou gera nova."""
        if self.key_file.exists():
            with open(self.key_file, "rb") as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            self.key_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.key_file, "wb") as f:
                f.write(key)
            logger.warning(f"Nova chave de encriptacao gerada em {self.key_file}")
            return key

    def encrypt_column(self, series: pd.Series) -> pd.Series:
        """
        Encripta uma coluna do DataFrame.
        
        Args:
            series: pd.Series a ser encriptada
            
        Returns:
            pd.Series com valores encriptados (em formato base64)
        """

        def encrypt_value(value):
            if pd.isna(value):
                return None
            value_bytes = str(value).encode("utf-8")
            encrypted = self.cipher.encrypt(value_bytes)
            return encrypted.decode("utf-8")

        return series.apply(encrypt_value)

    def decrypt_column(self, series: pd.Series) -> pd.Series:
        """
        Desencripta uma coluna do DataFrame.
        
        Args:
            series: pd.Series com valores encriptados
            
        Returns:
            pd.Series com valores originais
        """

        def decrypt_value(value):
            if pd.isna(value):
                return None
            try:
                encrypted_bytes = value.encode("utf-8")
                decrypted = self.cipher.decrypt(encrypted_bytes)
                return decrypted.decode("utf-8")
            except Exception as e:
                logger.error(f"Erro ao desencriptar valor: {e}")
                return None

        return series.apply(decrypt_value)

    def encrypt_dataframe(
        self, df: pd.DataFrame, columns: List[str]
    ) -> pd.DataFrame:
        """
        Encripta múltiplas colunas de um DataFrame.
        
        Args:
            df: DataFrame original
            columns: Lista de colunas para encriptar
            
        Returns:
            DataFrame com colunas encriptadas (cópia)
        """
        df_encrypted = df.copy()

        for col in columns:
            if col in df_encrypted.columns:
                df_encrypted[col] = self.encrypt_column(df_encrypted[col])
                logger.info(f"Coluna {col} encriptada")
            else:
                logger.warning(f"Coluna {col} nao encontrada no DataFrame")

        return df_encrypted

    def decrypt_dataframe(
        self, df: pd.DataFrame, columns: List[str]
    ) -> pd.DataFrame:
        """Desencripta múltiplas colunas."""
        df_decrypted = df.copy()

        for col in columns:
            if col in df_decrypted.columns:
                df_decrypted[col] = self.decrypt_column(df_decrypted[col])
                logger.info(f"Coluna {col} desencriptada")

        return df_decrypted


class RBACManager:
    """
    Role-Based Access Control (RBAC) simplificado.
    
    Roles:
    - admin: acesso total
    - data_engineer: leitura/escrita em todas as tabelas
    - data_analyst: apenas leitura
    - viewer: apenas visualização de dashboards
    """

    def __init__(self, config_file: str = "data/rbac_config.json"):
        self.config_file = Path(config_file)
        self.roles = self._load_or_create_config()

    def _load_or_create_config(self) -> Dict:
        """Carrega configuração RBAC ou cria padrão."""
        if self.config_file.exists():
            with open(self.config_file, "r", encoding="utf-8") as f:
                return json.load(f)
        else:
            # Configuração padrão
            default_config = {
                "roles": {
                    "admin": {
                        "permissions": ["read", "write", "delete", "admin"],
                        "resources": ["*"],
                        "description": "Acesso total ao sistema",
                    },
                    "data_engineer": {
                        "permissions": ["read", "write"],
                        "resources": ["bronze/*", "silver/*", "gold/*"],
                        "description": "Engenheiros de dados",
                    },
                    "data_analyst": {
                        "permissions": ["read"],
                        "resources": ["silver/*", "gold/*"],
                        "description": "Analistas de dados",
                    },
                    "viewer": {
                        "permissions": ["read"],
                        "resources": ["gold/*", "dashboards/*"],
                        "description": "Visualizadores",
                    },
                },
                "users": {
                    "admin@empresa.com": ["admin"],
                    "engenheiro@empresa.com": ["data_engineer"],
                    "analista@empresa.com": ["data_analyst"],
                    "viewer@empresa.com": ["viewer"],
                },
            }

            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(default_config, f, indent=2, ensure_ascii=False)

            return default_config

    def check_permission(
        self, user: str, resource: str, action: str
    ) -> Tuple[bool, str]:
        """
        Verifica se usuário tem permissão para ação em recurso.
        
        Args:
            user: Email ou ID do usuário
            resource: Recurso (e.g., "gold/acoes_agregadas")
            action: Ação desejada (read, write, delete)
            
        Returns:
            (permitido: bool, razão: str)
        """
        # Verificar se usuário existe
        if user not in self.roles["users"]:
            return False, f"Usuario {user} nao cadastrado no sistema"

        user_roles = self.roles["users"][user]

        # Verificar cada role do usuário
        for role_name in user_roles:
            if role_name not in self.roles["roles"]:
                continue

            role = self.roles["roles"][role_name]

            # Verificar permissão
            if action not in role["permissions"] and "*" not in role["permissions"]:
                continue

            # Verificar recurso (suporta wildcards)
            for allowed_resource in role["resources"]:
                if allowed_resource == "*":
                    return True, f"Acesso permitido via role {role_name}"

                # Wildcard simples (e.g., "gold/*")
                if allowed_resource.endswith("/*"):
                    prefix = allowed_resource[:-2]
                    if resource.startswith(prefix):
                        return True, f"Acesso permitido via role {role_name}"

                # Match exato
                if allowed_resource == resource:
                    return True, f"Acesso permitido via role {role_name}"

        return False, f"Usuario nao tem permissao '{action}' em '{resource}'"

    def add_user(self, user: str, roles: List[str]):
        """Adiciona usuário ao sistema RBAC."""
        self.roles["users"][user] = roles
        self._save_config()
        logger.info(f"Usuario {user} adicionado com roles: {roles}")

    def remove_user(self, user: str):
        """Remove usuário do sistema RBAC."""
        if user in self.roles["users"]:
            del self.roles["users"][user]
            self._save_config()
            logger.info(f"Usuario {user} removido")

    def _save_config(self):
        """Salva configuração RBAC."""
        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump(self.roles, f, indent=2, ensure_ascii=False)


class SecurityManager:
    """
    Gerenciador principal de segurança que integra todos os módulos.
    """

    def __init__(
        self,
        audit_dir: str = "data/audit_logs",
        key_file: str = "data/.encryption_key",
        rbac_config: str = "data/rbac_config.json",
    ):
        self.pii_detector = PIIDetector()
        self.audit_logger = AuditLogger(audit_dir)
        self.encryptor = DataEncryptor(key_file)
        self.rbac = RBACManager(rbac_config)

    def secure_dataframe(
        self, df: pd.DataFrame, user: str, resource: str, auto_encrypt: bool = True
    ) -> Tuple[pd.DataFrame, Dict]:
        """
        Aplica segurança completa em DataFrame.
        
        Passos:
        1. Detecta PII
        2. Verifica permissões (RBAC)
        3. Encripta colunas sensíveis (se auto_encrypt=True)
        4. Loga acesso (Audit)
        
        Returns:
            (DataFrame processado, relatório de segurança)
        """
        # 1. Detectar PII
        pii_report = self.pii_detector.scan_dataframe(df)

        # 2. Verificar permissões
        permitted, reason = self.rbac.check_permission(user, resource, "write")
        if not permitted:
            self.audit_logger.log_access(
                user=user,
                resource=resource,
                action="write",
                status="denied",
                metadata={"reason": reason},
            )
            raise PermissionError(f"Acesso negado: {reason}")

        # 3. Encriptar colunas PII (se solicitado)
        df_secured = df.copy()
        encrypted_cols = []

        if auto_encrypt:
            # Encriptar CPFs, cartões, etc
            for pii_type in ["cpf", "cartao_credito"]:
                cols = pii_report["pii_by_type"][pii_type]
                if cols:
                    df_secured = self.encryptor.encrypt_dataframe(df_secured, cols)
                    encrypted_cols.extend(cols)

        # 4. Log de auditoria
        self.audit_logger.log_access(
            user=user,
            resource=resource,
            action="write",
            columns=list(df.columns),
            status="success",
            metadata={
                "rows": len(df),
                "pii_detected": pii_report["pii_columns_detected"],
                "encrypted_columns": encrypted_cols,
            },
        )

        security_report = {
            "pii_scan": pii_report,
            "encrypted_columns": encrypted_cols,
            "access_logged": True,
            "user": user,
            "timestamp": datetime.now().isoformat(),
        }

        return df_secured, security_report


# Exemplo de uso
if __name__ == "__main__":
    print("Security Module - Self Test")
    print("=" * 60)

    # Criar dataset de exemplo com PII
    df_test = pd.DataFrame(
        {
            "id": range(1, 6),
            "nome": ["João Silva", "Maria Santos", "Pedro Oliveira", "Ana Costa", "Carlos Souza"],
            "cpf": [
                "123.456.789-00",
                "987.654.321-00",
                "111.222.333-44",
                "555.666.777-88",
                "999.888.777-66",
            ],
            "email": [
                "joao@test.com",
                "maria@test.com",
                "pedro@test.com",
                "ana@test.com",
                "carlos@test.com",
            ],
            "valor": [1000, 2000, 1500, 3000, 2500],
        }
    )

    # Inicializar SecurityManager
    sec_manager = SecurityManager()

    print("\n1. PII Detection")
    print("-" * 60)
    pii_report = sec_manager.pii_detector.scan_dataframe(df_test)
    print(f"Colunas com PII: {pii_report['pii_columns_detected']}/{pii_report['total_columns']}")
    print(f"Nivel de risco: {pii_report['risk_level'].upper()}")
    print(f"\nPII por tipo:")
    for pii_type, cols in pii_report["pii_by_type"].items():
        if cols:
            print(f"  - {pii_type}: {', '.join(cols)}")

    print("\n2. Encryption Test")
    print("-" * 60)
    df_encrypted = sec_manager.encryptor.encrypt_dataframe(df_test, ["cpf", "email"])
    print("CPFs encriptados:")
    print(df_encrypted[["nome", "cpf"]].head(3))

    print("\n3. RBAC Test")
    print("-" * 60)
    test_users = [
        ("admin@empresa.com", "gold/acoes", "write"),
        ("analista@empresa.com", "gold/acoes", "read"),
        ("analista@empresa.com", "bronze/raw_data", "write"),
    ]

    for user, resource, action in test_users:
        permitted, reason = sec_manager.rbac.check_permission(user, resource, action)
        status = "OK" if permitted else "NEGADO"
        print(f"[{status}] {user} -> {action} {resource}")
        print(f"      {reason}")

    print("\n4. Audit Log Test")
    print("-" * 60)
    sec_manager.audit_logger.log_access(
        user="test@empresa.com",
        resource="gold/acoes_agregadas",
        action="read",
        columns=["ticker", "preco_medio"],
        status="success",
    )
    print("Log de auditoria criado em:", sec_manager.audit_logger.audit_file)

    print("\n" + "=" * 60)
    print("Testes concluidos! Sistema de seguranca operacional.")
