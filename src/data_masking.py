"""
DataMasking - Classe para mascaramento de dados sensíveis (LGPD compliant).
Implementa diferentes técnicas de anonimização: hashing, redação e tokenização.
"""

import hashlib
import re
import pandas as pd
from typing import Optional


class DataMasking:
    """
    Classe para mascaramento de dados sensíveis (LGPD compliant).
    Implementa diferentes técnicas de anonimização.
    """
    
    @staticmethod
    def hash_cpf(cpf: str) -> Optional[str]:
        """
        Mascara CPF usando SHA-256 (irreversível).
        Mantém consistência para joins/agregações.
        
        Args:
            cpf: CPF no formato "123.456.789-00"
        
        Returns:
            Hash SHA-256 em hexadecimal (64 chars)
        
        Example:
            "123.456.789-00" -> "a3f5b9c2d8e1f4a7..."
        """
        if pd.isna(cpf) or not cpf:
            return None
        
        # Remover formatação
        cpf_clean = re.sub(r'[^\d]', '', str(cpf))
        
        # Hash SHA-256
        hash_obj = hashlib.sha256(cpf_clean.encode('utf-8'))
        return hash_obj.hexdigest()
    
    @staticmethod
    def redact_email(email: str) -> Optional[str]:
        """
        Redação parcial de email (mantém formato visível).
        
        Args:
            email: Email completo
        
        Returns:
            Email com redação parcial
        
        Example:
            "joao.silva@email.com" -> "j***@e****l.com"
        """
        if pd.isna(email) or not email:
            return None
        
        try:
            email_str = str(email)
            local, domain = email_str.split('@')
            
            # Ofuscar local (mantém 1 char)
            if len(local) > 1:
                masked_local = local[0] + '*' * (len(local) - 1)
            else:
                masked_local = local
            
            # Ofuscar domain (mantém primeiro e último char)
            domain_parts = domain.split('.')
            if len(domain_parts[0]) > 2:
                masked_domain_name = domain_parts[0][0] + '*' * (len(domain_parts[0]) - 2) + domain_parts[0][-1]
            else:
                masked_domain_name = domain_parts[0]
            
            masked_domain = masked_domain_name + '.' + domain_parts[-1]
            
            return f"{masked_local}@{masked_domain}"
        except:
            return "***@***.**"
    
    @staticmethod
    def redact_phone(phone: str) -> Optional[str]:
        """
        Redação parcial de telefone (mantém DDD e últimos 4 dígitos).
        
        Args:
            phone: Telefone no formato "(XX)XXXXX-XXXX"
        
        Returns:
            Telefone com redação parcial
        
        Example:
            "(11)98765-4321" -> "(11)****-4321"
        """
        if pd.isna(phone) or not phone:
            return None
        
        phone_str = str(phone)
        
        # Extrair apenas números
        digits = re.sub(r'[^\d]', '', phone_str)
        
        if len(digits) >= 10:
            # DDD (2 dígitos) + **** + últimos 4
            ddd = digits[:2]
            last_four = digits[-4:]
            return f"({ddd})****-{last_four}"
        else:
            return "(**)**-****"
    
    @staticmethod
    def tokenize_name(name: str, token_map: dict = None) -> Optional[str]:
        """
        Tokenização de nome (reversível com mapa de tokens).
        
        Args:
            name: Nome completo
            token_map: Dicionário para armazenar tokens (passa por referência)
        
        Returns:
            Token anônimo
        
        Example:
            "João Silva Santos" -> "CLIENTE_001"
        """
        if pd.isna(name) or not name:
            return None
        
        # Se token_map não fornecido, usar hash (irreversível)
        if token_map is None:
            hash_obj = hashlib.md5(str(name).encode('utf-8'))
            return f"CLIENTE_{hash_obj.hexdigest()[:8].upper()}"
        
        # Token reversível (armazenar no mapa)
        if name not in token_map:
            token_id = len(token_map) + 1
            token = f"CLIENTE_{token_id:03d}"
            token_map[name] = token
        
        return token_map[name]
    
    @classmethod
    def mask_dataframe(cls, df: pd.DataFrame, column_config: dict) -> pd.DataFrame:
        """
        Aplica mascaramento em múltiplas colunas de um DataFrame.
        
        Args:
            df: DataFrame com dados sensíveis
            column_config: Dicionário com configuração {col_name: mask_type}
                          mask_type pode ser: 'hash_cpf', 'redact_email', 'redact_phone', 'tokenize_name'
        
        Returns:
            DataFrame com dados mascarados
        
        Example:
            config = {
                'cpf': 'hash_cpf',
                'email': 'redact_email',
                'telefone': 'redact_phone',
                'nome': 'tokenize_name'
            }
            df_masked = DataMasking.mask_dataframe(df, config)
        """
        df_masked = df.copy()
        token_map = {}
        
        for col_name, mask_type in column_config.items():
            if col_name not in df_masked.columns:
                continue
            
            if mask_type == 'hash_cpf':
                df_masked[f'{col_name}_masked'] = df_masked[col_name].apply(cls.hash_cpf)
            elif mask_type == 'redact_email':
                df_masked[f'{col_name}_masked'] = df_masked[col_name].apply(cls.redact_email)
            elif mask_type == 'redact_phone':
                df_masked[f'{col_name}_masked'] = df_masked[col_name].apply(cls.redact_phone)
            elif mask_type == 'tokenize_name':
                df_masked[f'{col_name}_token'] = df_masked[col_name].apply(
                    lambda x: cls.tokenize_name(x, token_map)
                )
            
            # Remover coluna original
            df_masked = df_masked.drop(columns=[col_name])
        
        return df_masked, token_map
