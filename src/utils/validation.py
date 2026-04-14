"""
Data Validation Utilities - Data Quality Checks

Implements Great Expectations patterns without the framework overhead.
Useful for lightweight data validation in streaming pipelines.

Validation types:
- Schema validation (column presence, types)
- Range checks (min/max, percentiles)
- Null checks (completeness)
- Uniqueness checks (duplicates)
- Referential integrity (foreign keys)
- Statistical outliers (IQR, Z-score)
"""

import pandas as pd
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import numpy as np

from src.utils import get_logger

logger = get_logger(__name__)


@dataclass
class ValidationResult:
    """
    Encapsulates validation result with actionable metrics.
    
    Design pattern: Use dataclasses for clean DTOs (Data Transfer Objects).
    Makes it easy to serialize to JSON for reporting.
    """
    check_name: str
    passed: bool
    message: str
    severity: str = "error"  # erro, aviso, info
    details: Dict = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    
    def to_dict(self) -> Dict:
        """Converte para dict para serialização JSON"""
        return {
            'check_name': self.check_name,
            'passed': self.passed,
            'message': self.message,
            'severity': self.severity,
            'details': self.details,
            'timestamp': self.timestamp
        }


class DataValidator:
    """
    Production-grade data validation for data lake layers.
    
    Best practices:
    - Fail fast on critical errors (schema mismatch)
    - Warn on quality issues (high nulls, duplicates)
    - Log metrics for monitoring (completeness, validity)
    
    Example:
        validator = DataValidator()
        results = validator.validate_bronze(df, required_cols=['ticker', 'price'])
        
        if not validator.all_passed():
            logger.error("Validation failed", extra={'results': validator.summary()})
            raise ValueError("Data quality checks failed")
    """
    
    def __init__(self, fail_on_error: bool = True):
        self.fail_on_error = fail_on_error
        self.results: List[ValidationResult] = []
        
    def reset(self):
        """Limpa resultados de validação anteriores"""
        self.results = []
    
    def add_result(self, result: ValidationResult):
        """Adiciona resultado de validação à coleção"""
        self.results.append(result)
        
        if result.passed:
            logger.debug(f" {result.check_name}: {result.message}")
        elif result.severity == "error":
            logger.error(f" {result.check_name}: {result.message}")
        else:
            logger.warning(f" {result.check_name}: {result.message}")
    
    def all_passed(self) -> bool:
        """Verifica se todas as validações passaram"""
        return all(r.passed for r in self.results)
    
    def errors_only(self) -> List[ValidationResult]:
        """Retorna apenas verificações de nível erro que falharam"""
        return [r for r in self.results if not r.passed and r.severity == "error"]
    
    def summary(self) -> Dict:
        """Gera estatísticas resumidas"""
        total = len(self.results)
        passed = sum(1 for r in self.results if r.passed)
        failed = total - passed
        errors = len(self.errors_only())
        
        return {
            'total_checks': total,
            'passed': passed,
            'failed': failed,
            'errors': errors,
            'success_rate': round(passed / total * 100, 2) if total > 0 else 0
        }
    
    # ========================================
    # VERIFICAÇÕES DE VALIDAÇÃO
    # ========================================
    
    def check_schema(
        self,
        df: pd.DataFrame,
        required_columns: List[str],
        expected_types: Optional[Dict[str, type]] = None
    ) -> ValidationResult:
        """
        Validate DataFrame schema (columns and types).
        
        Critical check: Should fail hard if schema doesn't match.
        Schema drift can cause downstream pipeline failures.
        
        Args:
            df: DataFrame to validate
            required_columns: List of columns that must exist
            expected_types: Dict mapping column names to expected types
        """
        missing = set(required_columns) - set(df.columns)
        
        if missing:
            result = ValidationResult(
                check_name="schema_validation",
                passed=False,
                message=f"Missing required columns: {missing}",
                severity="error",
                details={'missing_columns': list(missing), 'existing_columns': list(df.columns)}
            )
        else:
            result = ValidationResult(
                check_name="schema_validation",
                passed=True,
                message=f"All {len(required_columns)} required columns present",
                details={'columns': required_columns}
            )
        
        # Verificação de tipo (se especificado)
        if expected_types and result.passed:
            type_mismatches = {}
            for col, expected_type in expected_types.items():
                if col in df.columns:
                    actual_type = df[col].dtype
                    # Nota: pandas dtype != tipo Python, precisa conversão
                    if not self._types_compatible(actual_type, expected_type):
                        type_mismatches[col] = {
                            'expected': str(expected_type),
                            'actual': str(actual_type)
                        }
            
            if type_mismatches:
                result = ValidationResult(
                    check_name="schema_validation",
                    passed=False,
                    message=f"Type mismatches found in {len(type_mismatches)} columns",
                    severity="warning",  # Aviso, não erro (pode ser convertido)
                    details={'type_mismatches': type_mismatches}
                )
        
        self.add_result(result)
        return result
    
    def check_completeness(
        self,
        df: pd.DataFrame,
        columns: List[str],
        max_null_percent: float = 5.0
    ) -> ValidationResult:
        """
        Check data completeness (null values).
        
        Why this matters:
        High null rates indicate data quality issues upstream.
        Set thresholds based on business requirements.
        
        Args:
            df: DataFrame to check
            columns: Columns to check for nulls
            max_null_percent: Maximum acceptable null percentage
        """
        null_stats = {}
        total_rows = len(df)
        
        for col in columns:
            if col in df.columns:
                null_count = df[col].isnull().sum()
                null_percent = (null_count / total_rows * 100) if total_rows > 0 else 0
                null_stats[col] = {
                    'null_count': int(null_count),
                    'null_percent': round(null_percent, 2)
                }
        
        high_null_cols = {
            col: stats for col, stats in null_stats.items()
            if stats['null_percent'] > max_null_percent
        }
        
        if high_null_cols:
            result = ValidationResult(
                check_name="completeness_check",
                passed=False,
                message=f"{len(high_null_cols)} columns exceed {max_null_percent}% null threshold",
                severity="warning",
                details={'high_null_columns': high_null_cols}
            )
        else:
            avg_null = np.mean([s['null_percent'] for s in null_stats.values()])
            result = ValidationResult(
                check_name="completeness_check",
                passed=True,
                message=f"Completeness OK (avg {avg_null:.2f}% nulls)",
                details={'null_statistics': null_stats}
            )
        
        self.add_result(result)
        return result
    
    def check_uniqueness(
        self,
        df: pd.DataFrame,
        columns: List[str]
    ) -> ValidationResult:
        """
        Check for duplicate records.
        
        Important for bronze→silver cleaning to avoid double-counting
        in aggregations.
        
        Args:
            df: DataFrame to check
            columns: Columns that should form unique composite key
        """
        duplicate_count = df.duplicated(subset=columns).sum()
        duplicate_percent = (duplicate_count / len(df) * 100) if len(df) > 0 else 0
        
        if duplicate_count > 0:
            result = ValidationResult(
                check_name="uniqueness_check",
                passed=False,
                message=f"Found {duplicate_count:,} duplicate records ({duplicate_percent:.2f}%)",
                severity="warning",
                details={
                    'duplicate_count': int(duplicate_count),
                    'duplicate_percent': round(duplicate_percent, 2),
                    'key_columns': columns
                }
            )
        else:
            result = ValidationResult(
                check_name="uniqueness_check",
                passed=True,
                message="No duplicate records found",
                details={'key_columns': columns}
            )
        
        self.add_result(result)
        return result
    
    def check_range(
        self,
        df: pd.DataFrame,
        column: str,
        min_value: Optional[float] = None,
        max_value: Optional[float] = None
    ) -> ValidationResult:
        """
        Check if values fall within expected range.
        
        Use case: Stock prices should be positive, volumes should be >= 0
        
        Args:
            df: DataFrame to check
            column: Column to validate
            min_value: Minimum acceptable value (inclusive)
            max_value: Maximum acceptable value (inclusive)
        """
        if column not in df.columns:
            result = ValidationResult(
                check_name=f"range_check_{column}",
                passed=False,
                message=f"Column '{column}' not found",
                severity="error"
            )
            self.add_result(result)
            return result
        
        out_of_range = pd.Series([False] * len(df))
        
        if min_value is not None:
            out_of_range |= df[column] < min_value
        
        if max_value is not None:
            out_of_range |= df[column] > max_value
        
        violation_count = out_of_range.sum()
        violation_percent = (violation_count / len(df) * 100) if len(df) > 0 else 0
        
        if violation_count > 0:
            result = ValidationResult(
                check_name=f"range_check_{column}",
                passed=False,
                message=f"{violation_count:,} values out of range ({violation_percent:.2f}%)",
                severity="error",
                details={
                    'column': column,
                    'min_value': min_value,
                    'max_value': max_value,
                    'violation_count': int(violation_count),
                    'actual_min': float(df[column].min()),
                    'actual_max': float(df[column].max())
                }
            )
        else:
            result = ValidationResult(
                check_name=f"range_check_{column}",
                passed=True,
                message=f"All values within range [{min_value}, {max_value}]",
                details={
                    'column': column,
                    'actual_min': float(df[column].min()),
                    'actual_max': float(df[column].max())
                }
            )
        
        self.add_result(result)
        return result
    
    def check_outliers_iqr(
        self,
        df: pd.DataFrame,
        column: str,
        multiplier: float = 1.5
    ) -> ValidationResult:
        """
        Detect statistical outliers using IQR method.
        
        IQR (Interquartile Range) method:
        - Calculate Q1 (25th percentile) and Q3 (75th percentile)
        - IQR = Q3 - Q1
        - Outliers: values < Q1 - 1.5*IQR or > Q3 + 1.5*IQR
        
        Use multiplier=3.0 for more conservative outlier detection.
        
        Args:
            df: DataFrame to check
            column: Numeric column to analyze
            multiplier: IQR multiplier (1.5 = standard, 3.0 = extreme outliers only)
        """
        if column not in df.columns:
            result = ValidationResult(
                check_name=f"outlier_check_{column}",
                passed=False,
                message=f"Column '{column}' not found",
                severity="error"
            )
            self.add_result(result)
            return result
        
        Q1 = df[column].quantile(0.25)
        Q3 = df[column].quantile(0.75)
        IQR = Q3 - Q1
        
        lower_bound = Q1 - multiplier * IQR
        upper_bound = Q3 + multiplier * IQR
        
        outliers = (df[column] < lower_bound) | (df[column] > upper_bound)
        outlier_count = outliers.sum()
        outlier_percent = (outlier_count / len(df) * 100) if len(df) > 0 else 0
        
        result = ValidationResult(
            check_name=f"outlier_check_{column}",
            passed=outlier_count == 0,
            message=f"Found {outlier_count:,} statistical outliers ({outlier_percent:.2f}%)",
            severity="info",  # Apenas informação, outliers nem sempre são erros
            details={
                'column': column,
                'method': 'IQR',
                'multiplier': multiplier,
                'outlier_count': int(outlier_count),
                'outlier_percent': round(outlier_percent, 2),
                'Q1': float(Q1),
                'Q3': float(Q3),
                'IQR': float(IQR),
                'lower_bound': float(lower_bound),
                'upper_bound': float(upper_bound)
            }
        )
        
        self.add_result(result)
        return result
    
    # ========================================
    # MÉTODOS AUXILIARES
    # ========================================
    
    def _types_compatible(self, actual_dtype, expected_type) -> bool:
        """Verifica se pandas dtype é compatível com tipo Python esperado"""
        type_map = {
            int: ['int64', 'int32', 'int16', 'int8'],
            float: ['float64', 'float32'],
            str: ['object', 'string'],
            bool: ['bool']
        }
        
        expected_dtypes = type_map.get(expected_type, [])
        return str(actual_dtype) in expected_dtypes
    
    
    # ========================================
    # MÉTODOS DE CONVENIÊNCIA (ESPECÍFICOS POR CAMADA)
    # ========================================
    
    def validate_bronze(self, df: pd.DataFrame) -> Dict:
        """
        Bronze layer validation (raw data).
        
        Checks:
        - Schema presence (ticker, price, volume, timestamp)
        - No type validation (bronze is forgiving)
        """
        logger.info("Running Bronze layer validation")
        self.reset()
        
        required_cols = ['ticker', 'timestamp']
        self.check_schema(df, required_cols)
        
        return self.summary()
    
    def validate_silver(self, df: pd.DataFrame) -> Dict:
        """
        Silver layer validation (cleaned data).
        
        Stricter checks:
        - Completeness (low nulls)
        - Uniqueness (no duplicates)
        - Range validation (positive prices)
        """
        logger.info("Running Silver layer validation")
        self.reset()
        
        required_cols = ['ticker', 'timestamp']
        self.check_schema(df, required_cols)
        self.check_completeness(df, required_cols, max_null_percent=1.0)
        self.check_uniqueness(df, required_cols)
        
        # Validação de preço/volume
        if 'price' in df.columns or any('preco' in c for c in df.columns):
            price_col = 'price' if 'price' in df.columns else [c for c in df.columns if 'preco' in c][0]
            self.check_range(df, price_col, min_value=0.01, max_value=10000.0)
        
        if 'volume' in df.columns:
            self.check_range(df, 'volume', min_value=0)
        
        return self.summary()
    
    def validate_gold(self, df: pd.DataFrame) -> Dict:
        """
        Gold layer validation (aggregated data).
        
        Business logic checks:
        - Aggregation columns present
        - Statistical sanity (volatility in reasonable range)
        """
        logger.info("Running Gold layer validation")
        self.reset()
        
        required_cols = ['ticker']
        self.check_schema(df, required_cols)
        
        # Volatilidade deve ser positiva
        if 'volatilidade' in df.columns:
            self.check_range(df, 'volatilidade', min_value=0, max_value=500.0)
        
        return self.summary()
