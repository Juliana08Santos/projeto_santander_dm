"""
Data Masking and Anonymization Module
=====================================
LGPD Compliance for Academia Santander Challenge

Features:
- CPF masking (123.456.789-01 → 123.***.***-01)
- Investor ID partial masking
- Price bucketing (anonymization)
- Volume categorization
- Irreversible hashing (SHA-256 with salt)

Usage:
    from data_masking import DataMasker
    
    masker = DataMasker(salt="your-secret-salt")
    masked_data = masker.apply_masking(original_data)
"""

import hashlib
import re
from typing import Dict, Any, Optional


class DataMasker:
    """
    LGPD-compliant data masking for sensitive financial information
    """
    
    def __init__(self, salt: Optional[str] = None):
        """
        Initialize DataMasker with optional salt for hashing
        
        Args:
            salt: Secret salt for irreversible hashing (recommended: 32+ chars)
        """
        self.salt = salt or "default-salt-change-in-production"
        
    def mask_cpf(self, cpf: str) -> str:
        """
        Mask CPF (Brazilian ID) - keeps first 3 and last 2 digits
        
        Examples:
            "123.456.789-01" → "123.***.***-01"
            "12345678901" → "123***901"
        
        Args:
            cpf: CPF string (with or without formatting)
            
        Returns:
            Masked CPF string
        """
        if not cpf:
            return ""
        
        # Remove formatting
        cpf_clean = re.sub(r'\D', '', cpf)
        
        if len(cpf_clean) != 11:
            return "INVALID_CPF"
        
        # Mask middle digits
        if '.' in cpf:
            # Formatted: 123.456.789-01
            return f"{cpf[:3]}.***.**{cpf[-3:]}"
        else:
            # Unformatted: 12345678901
            return f"{cpf_clean[:3]}***{cpf_clean[-2:]}"
    
    def mask_email(self, email: str) -> str:
        """
        Mask email address - keeps first char and domain
        
        Example:
            "user@example.com" → "u***@example.com"
        
        Args:
            email: Email address
            
        Returns:
            Masked email string
        """
        if not email or '@' not in email:
            return "***@***.***"
        
        local, domain = email.split('@', 1)
        
        if len(local) <= 1:
            masked_local = '*'
        else:
            masked_local = f"{local[0]}***"
        
        return f"{masked_local}@{domain}"
    
    def hash_sensitive(self, value: str) -> str:
        """
        Irreversible hash for highly sensitive data (LGPD Art. 18)
        
        Uses SHA-256 with salt - cannot be reversed
        
        Args:
            value: Sensitive string to hash
            
        Returns:
            64-character hexadecimal hash
        """
        if not value:
            return ""
        
        combined = f"{value}{self.salt}"
        return hashlib.sha256(combined.encode('utf-8')).hexdigest()
    
    def mask_investor_id(self, investor_id: str) -> str:
        """
        Mask investor ID - keeps first 3 and last 3 chars
        
        Example:
            "INV123456789" → "INV***789"
        
        Args:
            investor_id: Investor ID string
            
        Returns:
            Masked investor ID
        """
        if not investor_id or len(investor_id) < 6:
            return "***"
        
        return f"{investor_id[:3]}***{investor_id[-3:]}"
    
    def anonymize_price(self, price: float, bucket_size: float = 5.0) -> str:
        """
        Price bucketing for anonymization (k-anonymity)
        
        Examples:
            42.73 with bucket_size=5 → "40.00-45.00"
            127.85 with bucket_size=5 → "125.00-130.00"
        
        Args:
            price: Original price
            bucket_size: Size of price buckets (default: 5.0)
            
        Returns:
            Price range string (e.g. "40.00-45.00")
        """
        if price is None:
            return "N/A"
        if price < 0:
            return "INVALID"
        
        lower = int(price // bucket_size) * bucket_size
        upper = lower + bucket_size
        
        return f"{lower:.2f}-{upper:.2f}"
    
    def mask_volume(self, volume: int) -> str:
        """
        Volume categorization for anonymization
        
        Categories:
        - low: < 1000
        - medium: 1000 - 10000
        - high: 10000 - 100000
        - very_high: > 100000
        
        Args:
            volume: Trading volume
            
        Returns:
            Volume category string (lowercase)
        """
        if volume is None:
            return "unknown"
        if volume < 0:
            return "invalid"
        
        if volume < 1000:
            return "low"
        elif volume < 10000:
            return "medium"
        elif volume < 100000:
            return "high"
        else:
            return "very_high"
    
    def apply_masking(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply masking to a complete data dictionary
        
        Args:
            data: Dictionary with sensitive fields
            
        Returns:
            Dictionary with masked fields
        """
        masked = data.copy()
        
        # Mask CPF inline
        if 'cpf' in masked:
            masked['cpf'] = self.mask_cpf(masked['cpf'])
        
        # Mask investor_id inline
        if 'investor_id' in masked:
            masked['investor_id'] = self.mask_investor_id(masked['investor_id'])
        
        # Mask email inline
        if 'email' in masked:
            masked['email'] = self.mask_email(masked['email'])
        
        # Anonymize price (create new column)
        if 'price' in masked:
            masked['price_anonymized'] = self.anonymize_price(masked['price'])
        
        # Categorize volume (create new column)
        if 'volume' in masked:
            masked['volume_category'] = self.mask_volume(masked['volume'])
        
        # Hash any sensitive account fields
        for key in list(masked.keys()):
            if 'sensitive' in key.lower() or 'account' in key.lower():
                if key in masked:
                    masked[key] = self.hash_sensitive(str(masked[key]))
        
        return masked
    
    def mask_dataframe(self, df, columns_to_mask: Optional[Dict[str, str]] = None):
        """
        Apply masking to DataFrame columns
        
        Args:
            df: Pandas or Spark DataFrame
            columns_to_mask: Dict mapping {column_name: column_type}
                           Types: 'cpf', 'investor_id', 'email', 'price', 'volume'
            
        Returns:
            Masked DataFrame with new columns for anonymized data
        """
        df_masked = df.copy() if hasattr(df, 'copy') else df
        
        if not columns_to_mask:
            return df_masked
        
        for col_name, col_type in columns_to_mask.items():
            if col_name not in df.columns:
                continue
            
            if hasattr(df_masked, 'withColumn'):  # Spark DataFrame
                from pyspark.sql.functions import udf
                from pyspark.sql.types import StringType
                
                if col_type == 'cpf':
                    mask_udf = udf(self.mask_cpf, StringType())
                    df_masked = df_masked.withColumn(col_name, mask_udf(col_name))
                elif col_type == 'investor_id':
                    mask_udf = udf(self.mask_investor_id, StringType())
                    df_masked = df_masked.withColumn(col_name, mask_udf(col_name))
                elif col_type == 'email':
                    mask_udf = udf(self.mask_email, StringType())
                    df_masked = df_masked.withColumn(col_name, mask_udf(col_name))
                elif col_type == 'price':
                    mask_udf = udf(lambda x: self.anonymize_price(x), StringType())
                    df_masked = df_masked.withColumn(f'{col_name}_anonymized', mask_udf(col_name))
                elif col_type == 'volume':
                    mask_udf = udf(lambda x: self.mask_volume(x), StringType())
                    df_masked = df_masked.withColumn(f'{col_name}_category', mask_udf(col_name))
            else:  # Pandas DataFrame
                if col_type == 'cpf':
                    df_masked[col_name] = df_masked[col_name].apply(self.mask_cpf)
                elif col_type == 'investor_id':
                    df_masked[col_name] = df_masked[col_name].apply(self.mask_investor_id)
                elif col_type == 'email':
                    df_masked[col_name] = df_masked[col_name].apply(self.mask_email)
                elif col_type == 'price':
                    df_masked[f'{col_name}_anonymized'] = df_masked[col_name].apply(self.anonymize_price)
                elif col_type == 'volume':
                    df_masked[f'{col_name}_category'] = df_masked[col_name].apply(self.mask_volume)
        
        return df_masked


# Backwards compatibility
class DataMasking(DataMasker):
    """Alias for backwards compatibility"""
    
    @staticmethod
    def hash_cpf(cpf: str) -> Optional[str]:
        """Legacy method - use DataMasker.hash_sensitive() instead"""
        if not cpf:
            return None
        masker = DataMasker()
        return masker.hash_sensitive(cpf)


class DataAnonymizer:
    """
    Data anonymization techniques for LGPD compliance
    
    Provides k-anonymity and differential privacy methods
    """
    
    @staticmethod
    def k_anonymity(df, quasi_identifiers: list, k: int = 5):
        """
        Ensure k-anonymity by grouping records
        
        Args:
            df: Pandas DataFrame
            quasi_identifiers: List of column names to generalize
            k: Minimum group size (default: 5)
            
        Returns:
            DataFrame with k-anonymity applied
        """
        # Group by quasi-identifiers and filter groups with size >= k
        grouped = df.groupby(quasi_identifiers).filter(lambda x: len(x) >= k)
        return grouped
    
    @staticmethod
    def add_noise(df, columns: list, noise_percentage: float = 0.05):
        """
        Add random noise for differential privacy
        
        Args:
            df: Pandas DataFrame
            columns: List of column names to add noise to
            noise_percentage: Percentage of noise to add (default: 0.05 = 5%)
            
        Returns:
            DataFrame with noise added to specified columns
        """
        import numpy as np
        
        df_noisy = df.copy()
        
        for col in columns:
            if col in df_noisy.columns:
                # Add Gaussian noise proportional to value
                noise = df_noisy[col] * np.random.normal(0, noise_percentage, len(df_noisy))
                df_noisy[col] = df_noisy[col] + noise
        
        return df_noisy

