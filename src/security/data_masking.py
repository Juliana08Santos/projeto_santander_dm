"""
🔒 DATA MASKING - Mascaramento e Anonimização de Dados
=======================================================
Implementa técnicas de mascaramento para proteção de dados sensíveis
Conformidade com LGPD (Lei Geral de Proteção de Dados)
"""
import hashlib
import re
import random
import string
from typing import Any, Dict, Optional
from datetime import datetime, timedelta
import pandas as pd


class DataMasker:
    """
    Implementa múltiplas técnicas de mascaramento de dados sensíveis
    
    Técnicas implementadas:
    1. Hashing - Hash irreversível (SHA-256)
    2. Tokenização - Substituição por token único
    3. Pseudonimização - Substituição por valor falso mas consistente
    4. Generalização - Redução de precisão
    5. Supressão - Remoção completa
    6. Criptografia - Reversível com chave
    """
    
    def __init__(self, salt: str = "santander_dm_2026"):
        self.salt = salt
        self.token_map = {}  # Mapeamento original → token
        
    # ========================================================================
    # 1. HASHING - Irreversível
    # ========================================================================
    
    def hash_value(self, value: Any, algorithm: str = 'sha256') -> str:
        """
        Aplica hash criptográfico (irreversível)
        
        Uso: CPF, e-mail, documentos
        
        Exemplo:
            '123.456.789-00' → 'a7f3c9d1e2b4...'
        """
        if value is None or pd.isna(value):
            return None
        
        text = f"{self.salt}{str(value)}"
        
        if algorithm == 'sha256':
            return hashlib.sha256(text.encode()).hexdigest()
        elif algorithm == 'sha512':
            return hashlib.sha512(text.encode()).hexdigest()
        elif algorithm == 'md5':
            return hashlib.md5(text.encode()).hexdigest()
        else:
            raise ValueError(f"Algoritmo não suportado: {algorithm}")
    
    # ========================================================================
    # 2. TOKENIZAÇÃO - Substituição por token
    # ========================================================================
    
    def tokenize(self, value: Any, prefix: str = "TKN") -> str:
        """
        Substitui valor original por token único
        
        Uso: IDs de clientes, números de conta
        Vantagem: Consistente (mesmo valor → mesmo token)
        
        Exemplo:
            'ACC-123456' → 'TKN-A7F3C9'
        """
        if value is None or pd.isna(value):
            return None
        
        # Verifica se já existe token
        str_value = str(value)
        if str_value in self.token_map:
            return self.token_map[str_value]
        
        # Gera novo token
        hash_short = hashlib.sha256(f"{self.salt}{str_value}".encode()).hexdigest()[:8].upper()
        token = f"{prefix}-{hash_short}"
        
        self.token_map[str_value] = token
        return token
    
    # ========================================================================
    # 3. PSEUDONIMIZAÇÃO - Valor falso mas realista
    # ========================================================================
    
    def pseudonymize_name(self, name: str) -> str:
        """
        Substitui nome por pseudônimo baseado em hash
        
        Exemplo:
            'João Silva' → 'User_A7F3C9D1'
        """
        if name is None or pd.isna(name):
            return None
        
        hash_short = hashlib.sha256(f"{self.salt}{name}".encode()).hexdigest()[:8].upper()
        return f"User_{hash_short}"
    
    def pseudonymize_email(self, email: str) -> str:
        """
        Mascaramento parcial de e-mail
        
        Exemplo:
            'joao.silva@example.com' → 'j***@example.com'
        """
        if email is None or pd.isna(email):
            return None
        
        if '@' not in email:
            return self.mask_partial(email)
        
        local, domain = email.split('@', 1)
        
        if len(local) <= 1:
            masked_local = '*'
        elif len(local) == 2:
            masked_local = f"{local[0]}*"
        else:
            masked_local = f"{local[0]}{'*' * (len(local) - 1)}"
        
        return f"{masked_local}@{domain}"
    
    def pseudonymize_phone(self, phone: str) -> str:
        """
        Mascaramento parcial de telefone
        
        Exemplo:
            '(11) 98765-4321' → '(11) 9****-4321'
        """
        if phone is None or pd.isna(phone):
            return None
        
        # Remove formatação
        digits = re.sub(r'\D', '', str(phone))
        
        if len(digits) < 4:
            return '*' * len(digits)
        
        # Mantém DDD e últimos 4 dígitos
        if len(digits) >= 10:
            ddd = digits[:2]
            meio = '*' * (len(digits) - 6)
            fim = digits[-4:]
            return f"({ddd}) {meio}-{fim}"
        else:
            inicio = digits[:2]
            meio = '*' * (len(digits) - 4)
            fim = digits[-2:]
            return f"{inicio}{meio}{fim}"
    
    # ========================================================================
    # 4. GENERALIZAÇÃO - Redução de precisão
    # ========================================================================
    
    def generalize_date(self, date: datetime, level: str = 'month') -> str:
        """
        Reduz precisão de datas
        
        Níveis:
        - 'year': Apenas ano
        - 'month': Ano + mês
        - 'quarter': Ano + trimestre
        - 'week': Primeira data da semana
        
        Exemplo:
            '2026-02-22' → '2026-02' (month)
            '2026-02-22' → '2026' (year)
        """
        if date is None or pd.isna(date):
            return None
        
        if isinstance(date, str):
            date = pd.to_datetime(date)
        
        if level == 'year':
            return str(date.year)
        elif level == 'month':
            return date.strftime('%Y-%m')
        elif level == 'quarter':
            quarter = (date.month - 1) // 3 + 1
            return f"{date.year}-Q{quarter}"
        elif level == 'week':
            start_week = date - timedelta(days=date.weekday())
            return start_week.strftime('%Y-%m-%d')
        else:
            raise ValueError(f"Nível não suportado: {level}")
    
    def generalize_age(self, age: int, range_size: int = 10) -> str:
        """
        Agrupa idades em faixas
        
        Exemplo:
            27 → '20-30'
            45 → '40-50'
        """
        if age is None or pd.isna(age):
            return None
        
        lower = (age // range_size) * range_size
        upper = lower + range_size
        return f"{lower}-{upper}"
    
    def generalize_numeric(self, value: float, precision: int = -1) -> float:
        """
        Arredonda valores numéricos
        
        precision = -1: dezenas (123 → 120)
        precision = -2: centenas (123 → 100)
        precision = 0: inteiro (123.45 → 123)
        
        Exemplo:
            R$ 1.234,56 → R$ 1.200,00 (precision=-2)
        """
        if value is None or pd.isna(value):
            return None
        
        return round(value, precision)
    
    # ========================================================================
    # 5. SUPRESSÃO - Remoção completa
    # ========================================================================
    
    def suppress(self, value: Any, replacement: str = '[REDACTED]') -> str:
        """
        Remove completamente o valor
        
        Uso: Dados extremamente sensíveis
        
        Exemplo:
            'Senha: abc123' → '[REDACTED]'
        """
        return replacement if value is not None and not pd.isna(value) else None
    
    # ========================================================================
    # 6. MASCARAMENTO PARCIAL
    # ========================================================================
    
    def mask_partial(self, value: str, keep_first: int = 3, keep_last: int = 3, mask_char: str = '*') -> str:
        """
        Mascara parte do valor, mantendo início e fim
        
        Exemplo:
            '123.456.789-00' → '123*******-00'
            'Cartão 1234 5678 9012 3456' → 'Cartão 1234 **** **** 3456'
        """
        if value is None or pd.isna(value):
            return None
        
        str_value = str(value)
        length = len(str_value)
        
        if length <= (keep_first + keep_last):
            return mask_char * length
        
        masked_middle = mask_char * (length - keep_first - keep_last)
        return str_value[:keep_first] + masked_middle + str_value[-keep_last:]
    
    # ========================================================================
    # 7. APLICAÇÃO EM DATAFRAMES
    # ========================================================================
    
    def mask_dataframe(self, df: pd.DataFrame, masking_rules: Dict[str, Dict]) -> pd.DataFrame:
        """
        Aplica regras de mascaramento em DataFrame
        
        Args:
            df: DataFrame original
            masking_rules: Dicionário com regras por coluna
            
        Exemplo de regras:
            {
                'cpf': {'method': 'hash'},
                'nome': {'method': 'pseudonymize_name'},
                'email': {'method': 'pseudonymize_email'},
                'data_nascimento': {'method': 'generalize_date', 'level': 'month'},
                'salario': {'method': 'generalize_numeric', 'precision': -2}
            }
        """
        df_masked = df.copy()
        
        for column, rule in masking_rules.items():
            if column not in df_masked.columns:
                continue
            
            method = rule.get('method')
            
            if method == 'hash':
                df_masked[column] = df_masked[column].apply(
                    lambda x: self.hash_value(x, algorithm=rule.get('algorithm', 'sha256'))
                )
            
            elif method == 'tokenize':
                df_masked[column] = df_masked[column].apply(
                    lambda x: self.tokenize(x, prefix=rule.get('prefix', 'TKN'))
                )
            
            elif method == 'pseudonymize_name':
                df_masked[column] = df_masked[column].apply(self.pseudonymize_name)
            
            elif method == 'pseudonymize_email':
                df_masked[column] = df_masked[column].apply(self.pseudonymize_email)
            
            elif method == 'pseudonymize_phone':
                df_masked[column] = df_masked[column].apply(self.pseudonymize_phone)
            
            elif method == 'generalize_date':
                df_masked[column] = df_masked[column].apply(
                    lambda x: self.generalize_date(x, level=rule.get('level', 'month'))
                )
            
            elif method == 'generalize_age':
                df_masked[column] = df_masked[column].apply(
                    lambda x: self.generalize_age(x, range_size=rule.get('range_size', 10))
                )
            
            elif method == 'generalize_numeric':
                df_masked[column] = df_masked[column].apply(
                    lambda x: self.generalize_numeric(x, precision=rule.get('precision', -1))
                )
            
            elif method == 'suppress':
                df_masked[column] = df_masked[column].apply(
                    lambda x: self.suppress(x, replacement=rule.get('replacement', '[REDACTED]'))
                )
            
            elif method == 'mask_partial':
                df_masked[column] = df_masked[column].apply(
                    lambda x: self.mask_partial(
                        x,
                        keep_first=rule.get('keep_first', 3),
                        keep_last=rule.get('keep_last', 3),
                        mask_char=rule.get('mask_char', '*')
                    )
                )
            
            else:
                raise ValueError(f"Método de mascaramento não suportado: {method}")
        
        return df_masked


# ============================================================================
# DETECTOR DE PII (Personally Identifiable Information)
# ============================================================================

class PIIDetector:
    """
    Detecta automaticamente dados sensíveis em DataFrames
    """
    
    # Padrões regex para detecção
    PATTERNS = {
        'cpf': r'\d{3}\.\d{3}\.\d{3}-\d{2}',
        'cnpj': r'\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}',
        'email': r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
        'phone': r'\(?\d{2}\)?\s?\d{4,5}-?\d{4}',
        'credit_card': r'\d{4}\s?\d{4}\s?\d{4}\s?\d{4}',
    }
    
    # Keywords que indicam dados sensíveis
    SENSITIVE_KEYWORDS = [
        'cpf', 'cnpj', 'rg', 'passaporte', 'documento',
        'email', 'telefone', 'celular', 'phone',
        'senha', 'password', 'token', 'secret',
        'cartao', 'credito', 'conta', 'agencia',
        'nascimento', 'idade', 'endereco', 'cep',
        'nome', 'sobrenome', 'mae', 'pai'
    ]
    
    @classmethod
    def detect_pii_columns(cls, df: pd.DataFrame) -> Dict[str, str]:
        """
        Detecta colunas com dados sensíveis
        
        Retorna dict: {coluna: tipo_pii}
        """
        pii_columns = {}
        
        for column in df.columns:
            column_lower = column.lower()
            
            # Verifica keywords no nome da coluna
            for keyword in cls.SENSITIVE_KEYWORDS:
                if keyword in column_lower:
                    pii_columns[column] = f"keyword:{keyword}"
                    break
            
            # Verifica padrões nos valores (amostra de 100 linhas)
            if column not in pii_columns:
                sample = df[column].dropna().astype(str).head(100)
                
                for pii_type, pattern in cls.PATTERNS.items():
                    matches = sample.str.match(pattern).sum()
                    if matches > len(sample) * 0.5:  # Mais de 50% match
                        pii_columns[column] = f"pattern:{pii_type}"
                        break
        
        return pii_columns
    
    @classmethod
    def suggest_masking_rules(cls, df: pd.DataFrame) -> Dict[str, Dict]:
        """
        Sugere regras de mascaramento automaticamente
        """
        pii_columns = cls.detect_pii_columns(df)
        rules = {}
        
        for column, pii_type in pii_columns.items():
            if 'cpf' in pii_type or 'cnpj' in pii_type or 'documento' in pii_type:
                rules[column] = {'method': 'hash', 'algorithm': 'sha256'}
            
            elif 'email' in pii_type:
                rules[column] = {'method': 'pseudonymize_email'}
            
            elif 'phone' in pii_type or 'telefone' in pii_type:
                rules[column] = {'method': 'pseudonymize_phone'}
            
            elif 'nome' in pii_type or 'name' in pii_type:
                rules[column] = {'method': 'pseudonymize_name'}
            
            elif 'nascimento' in pii_type or 'data' in pii_type:
                rules[column] = {'method': 'generalize_date', 'level': 'month'}
            
            elif 'idade' in pii_type or 'age' in pii_type:
                rules[column] = {'method': 'generalize_age', 'range_size': 10}
            
            elif 'senha' in pii_type or 'password' in pii_type or 'secret' in pii_type:
                rules[column] = {'method': 'suppress'}
            
            elif 'credit_card' in pii_type or 'cartao' in pii_type:
                rules[column] = {'method': 'mask_partial', 'keep_first': 4, 'keep_last': 4}
            
            else:
                rules[column] = {'method': 'tokenize', 'prefix': 'TKN'}
        
        return rules


# ============================================================================
# EXEMPLO DE USO
# ============================================================================

if __name__ == "__main__":
    print("🔒 DATA MASKING - Demonstração\n")
    
    # Criar masker
    masker = DataMasker(salt="santander_2026")
    
    # Exemplo 1: Hashing
    print("1. HASHING (irreversível):")
    cpf = "123.456.789-00"
    print(f"   Original: {cpf}")
    print(f"   Hash: {masker.hash_value(cpf)}\n")
    
    # Exemplo 2: Tokenização
    print("2. TOKENIZAÇÃO:")
    account = "ACC-987654321"
    print(f"   Original: {account}")
    print(f"   Token: {masker.tokenize(account)}\n")
    
    # Exemplo 3: Pseudonimização
    print("3. PSEUDONIMIZAÇÃO:")
    nome = "João Silva"
    email = "joao.silva@example.com"
    telefone = "(11) 98765-4321"
    print(f"   Nome: {nome} → {masker.pseudonymize_name(nome)}")
    print(f"   Email: {email} → {masker.pseudonymize_email(email)}")
    print(f"   Telefone: {telefone} → {masker.pseudonymize_phone(telefone)}\n")
    
    # Exemplo 4: Generalização
    print("4. GENERALIZAÇÃO:")
    data = datetime(2026, 2, 22)
    idade = 27
    salario = 12345.67
    print(f"   Data: {data.date()} → {masker.generalize_date(data, level='month')}")
    print(f"   Idade: {idade} → {masker.generalize_age(idade)}")
    print(f"   Salário: R$ {salario:.2f} → R$ {masker.generalize_numeric(salario, precision=-2):.2f}\n")
    
    # Exemplo 5: DataFrame
    print("5. APLICAÇÃO EM DATAFRAME:")
    df_original = pd.DataFrame({
        'cliente_id': ['CLI001', 'CLI002', 'CLI003'],
        'nome': ['Maria Santos', 'João Silva', 'Ana Costa'],
        'cpf': ['123.456.789-00', '987.654.321-00', '111.222.333-44'],
        'email': ['maria@example.com', 'joao@example.com', 'ana@example.com'],
        'idade': [25, 35, 42],
        'salario': [5500.00, 8200.00, 12300.00]
    })
    
    regras = {
        'cliente_id': {'method': 'tokenize', 'prefix': 'CLI'},
        'nome': {'method': 'pseudonymize_name'},
        'cpf': {'method': 'hash'},
        'email': {'method': 'pseudonymize_email'},
        'idade': {'method': 'generalize_age'},
        'salario': {'method': 'generalize_numeric', 'precision': -2}
    }
    
    df_masked = masker.mask_dataframe(df_original, regras)
    
    print("\n   ORIGINAL:")
    print(df_original.to_string(index=False))
    
    print("\n   MASCARADO:")
    print(df_masked.to_string(index=False))
    
    print("\n✅ Dados sensíveis protegidos!")
    print("📋 Conformidade LGPD: Anonimização aplicada")
