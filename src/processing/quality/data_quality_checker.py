"""
Sistema de Data Quality com Great Expectations
Validações automáticas: completude, unicidade, range, freshness
Com progresso a cada 15 minutos e alertas quando qualidade < 95%
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import json
import time
from typing import Dict, List, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')

# Imports condicionais para Great Expectations
try:
    import great_expectations as ge
    GE_AVAILABLE = True
except (ImportError, KeyboardInterrupt, Exception):
    GE_AVAILABLE = False


class ProgressTracker:
    """Rastreador de progresso com updates a cada 15 minutos"""
    
    def __init__(self, total_steps: int, interval_minutes: int = 15):
        self.total_steps = total_steps
        self.current_step = 0
        self.start_time = datetime.now()
        self.last_update = self.start_time
        self.interval_minutes = interval_minutes
        self.step_times = []
        
    def update(self, step_name: str):
        """Atualiza progresso e mostra mensagem se passou intervalo"""
        self.current_step += 1
        now = datetime.now()
        step_duration = (now - self.last_update).total_seconds()
        self.step_times.append(step_duration)
        
        # Calcula tempo decorrido
        elapsed = now - self.start_time
        elapsed_minutes = elapsed.total_seconds() / 60
        
        # Verifica se passou o intervalo
        time_since_last = (now - self.last_update).total_seconds() / 60
        
        if time_since_last >= self.interval_minutes or self.current_step == self.total_steps:
            self._show_progress(elapsed_minutes, step_name)
            self.last_update = now
    
    def _show_progress(self, elapsed_minutes: float, current_step: str):
        """Mostra mensagem de progresso detalhada"""
        progress_pct = (self.current_step / self.total_steps) * 100
        
        # Estima tempo restante baseado em média dos passos
        if len(self.step_times) > 0:
            avg_step_time = np.mean(self.step_times)
            remaining_steps = self.total_steps - self.current_step
            estimated_remaining = (avg_step_time * remaining_steps) / 60  # em minutos
        else:
            estimated_remaining = 0
        
        print("\n" + "="*60)
        print(f"[DADOS] PROGRESSO DATA QUALITY - {datetime.now().strftime('%H:%M:%S')}")
        print("="*60)
        print(f"[OK] Concluído: {self.current_step}/{self.total_steps} etapas ({progress_pct:.1f}%)")
        print(f"[TEMPO]  Tempo decorrido: {elapsed_minutes:.1f} minutos")
        print(f"[AGUARDE] Tempo estimado restante: {estimated_remaining:.1f} minutos")
        print(f" Etapa atual: {current_step}")
        
        # Barra de progresso visual
        bar_length = 40
        filled = int(bar_length * progress_pct / 100)
        bar = "" * filled + "" * (bar_length - filled)
        print(f"[{bar}] {progress_pct:.1f}%")
        print("="*60 + "\n")


class DataQualityChecker:
    """
    Sistema completo de Data Quality
    - Validações automáticas com Great Expectations (se disponível)
    - Métricas de qualidade (completude, unicidade, range, freshness)
    - Relatórios HTML
    - SLAs e alertas
    - Histórico de qualidade
    """
    
    def __init__(self, 
                 project_root: str = ".",
                 quality_threshold: float = 0.95,
                 enable_alerts: bool = True):
        """
        Args:
            project_root: Raiz do projeto
            quality_threshold: Limite mínimo de qualidade (0-1)
            enable_alerts: Habilitar alertas quando qualidade < threshold
        """
        self.project_root = Path(project_root)
        self.quality_threshold = quality_threshold
        self.enable_alerts = enable_alerts
        
        # Diretórios
        self.quality_dir = self.project_root / "data" / "quality"
        self.reports_dir = self.quality_dir / "reports"
        self.history_dir = self.quality_dir / "history"
        self.alerts_dir = self.quality_dir / "alerts"
        
        # Criar estrutura
        for dir_path in [self.quality_dir, self.reports_dir, 
                        self.history_dir, self.alerts_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)
        
        # Métricas do último check
        self.last_results = {}
        
        print(f"[OK] DataQualityChecker inicializado")
        print(f"   Threshold: {quality_threshold*100}%")
        print(f"   Great Expectations: {'Disponivel' if GE_AVAILABLE else 'Indisponivel (usando validacoes customizadas)'}")
    
    def validate_completeness(self, df: pd.DataFrame, 
                             critical_columns: List[str] = None) -> Dict:
        """
        Valida completude dos dados (ausência de nulos)
        
        Args:
            df: DataFrame para validar
            critical_columns: Colunas críticas que não podem ter nulos
        
        Returns:
            Dict com métricas de completude
        """
        if critical_columns is None:
            critical_columns = df.columns.tolist()
        
        total_cells = len(df) * len(df.columns)
        null_cells = df.isnull().sum().sum()
        completeness_score = 1 - (null_cells / total_cells) if total_cells > 0 else 0
        
        # Análise por coluna
        column_stats = {}
        for col in df.columns:
            null_count = df[col].isnull().sum()
            null_pct = (null_count / len(df)) * 100 if len(df) > 0 else 0
            is_critical = col in critical_columns
            
            column_stats[col] = {
                'null_count': int(null_count),
                'null_percentage': float(null_pct),
                'is_critical': is_critical,
                'status': 'FAIL' if (is_critical and null_count > 0) else 'PASS'
            }
        
        return {
            'metric': 'completeness',
            'score': float(completeness_score),
            'passed': completeness_score >= self.quality_threshold,
            'total_cells': int(total_cells),
            'null_cells': int(null_cells),
            'column_stats': column_stats,
            'timestamp': datetime.now().isoformat()
        }
    
    def validate_uniqueness(self, df: pd.DataFrame, 
                           unique_columns: List[str]) -> Dict:
        """
        Valida unicidade de colunas específicas
        
        Args:
            df: DataFrame para validar
            unique_columns: Colunas que devem ter valores únicos
        
        Returns:
            Dict com métricas de unicidade
        """
        results = {}
        all_passed = True
        
        for col in unique_columns:
            if col not in df.columns:
                results[col] = {
                    'status': 'SKIP',
                    'reason': 'Column not found'
                }
                continue
            
            total_values = len(df)
            unique_values = df[col].nunique()
            duplicate_count = total_values - unique_values
            uniqueness_score = unique_values / total_values if total_values > 0 else 0
            
            passed = uniqueness_score >= self.quality_threshold
            all_passed = all_passed and passed
            
            results[col] = {
                'total_values': int(total_values),
                'unique_values': int(unique_values),
                'duplicate_count': int(duplicate_count),
                'uniqueness_score': float(uniqueness_score),
                'status': 'PASS' if passed else 'FAIL'
            }
        
        return {
            'metric': 'uniqueness',
            'passed': all_passed,
            'column_stats': results,
            'timestamp': datetime.now().isoformat()
        }
    
    def validate_range(self, df: pd.DataFrame, 
                      range_rules: Dict[str, Dict]) -> Dict:
        """
        Valida se valores estão dentro de ranges esperados
        
        Args:
            df: DataFrame para validar
            range_rules: {
                'column_name': {
                    'min': valor_minimo,
                    'max': valor_maximo,
                    'allow_null': bool
                }
            }
        
        Returns:
            Dict com métricas de range
        """
        results = {}
        all_passed = True
        
        for col, rules in range_rules.items():
            if col not in df.columns:
                results[col] = {
                    'status': 'SKIP',
                    'reason': 'Column not found'
                }
                continue
            
            min_val = rules.get('min')
            max_val = rules.get('max')
            allow_null = rules.get('allow_null', False)
            
            # Filtra nulos se permitido
            col_data = df[col].dropna() if allow_null else df[col]
            
            # Conta violações
            violations = 0
            if min_val is not None:
                violations += (col_data < min_val).sum()
            if max_val is not None:
                violations += (col_data > max_val).sum()
            
            total_values = len(col_data)
            compliance_score = 1 - (violations / total_values) if total_values > 0 else 0
            passed = compliance_score >= self.quality_threshold
            all_passed = all_passed and passed
            
            results[col] = {
                'min_allowed': min_val,
                'max_allowed': max_val,
                'actual_min': float(col_data.min()) if len(col_data) > 0 else None,
                'actual_max': float(col_data.max()) if len(col_data) > 0 else None,
                'violations': int(violations),
                'compliance_score': float(compliance_score),
                'status': 'PASS' if passed else 'FAIL'
            }
        
        return {
            'metric': 'range',
            'passed': all_passed,
            'column_stats': results,
            'timestamp': datetime.now().isoformat()
        }
    
    def validate_freshness(self, df: pd.DataFrame, 
                          timestamp_column: str,
                          max_age_hours: float = 24) -> Dict:
        """
        Valida se dados são recentes (freshness)
        
        Args:
            df: DataFrame para validar
            timestamp_column: Nome da coluna de timestamp
            max_age_hours: Idade máxima permitida em horas
        
        Returns:
            Dict com métricas de freshness
        """
        if timestamp_column not in df.columns:
            return {
                'metric': 'freshness',
                'passed': False,
                'error': f'Column {timestamp_column} not found',
                'timestamp': datetime.now().isoformat()
            }
        
        try:
            # Converte para datetime se necessário
            if df[timestamp_column].dtype == 'object':
                df[timestamp_column] = pd.to_datetime(df[timestamp_column])
            
            now = pd.Timestamp.now()
            max_timestamp = df[timestamp_column].max()
            min_timestamp = df[timestamp_column].min()
            
            # Calcula idade dos dados
            data_age_hours = (now - max_timestamp).total_seconds() / 3600
            data_span_hours = (max_timestamp - min_timestamp).total_seconds() / 3600
            
            passed = data_age_hours <= max_age_hours
            
            # Conta registros frescos vs stale
            fresh_threshold = now - pd.Timedelta(hours=max_age_hours)
            fresh_count = (df[timestamp_column] >= fresh_threshold).sum()
            stale_count = len(df) - fresh_count
            freshness_score = fresh_count / len(df) if len(df) > 0 else 0
            
            return {
                'metric': 'freshness',
                'passed': passed,
                'max_age_hours': max_age_hours,
                'actual_age_hours': float(data_age_hours),
                'data_span_hours': float(data_span_hours),
                'freshness_score': float(freshness_score),
                'fresh_records': int(fresh_count),
                'stale_records': int(stale_count),
                'oldest_record': min_timestamp.isoformat(),
                'newest_record': max_timestamp.isoformat(),
                'status': 'PASS' if passed else 'FAIL',
                'timestamp': datetime.now().isoformat()
            }
        
        except Exception as e:
            return {
                'metric': 'freshness',
                'passed': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def validate_schema(self, df: pd.DataFrame, 
                       expected_schema: Dict[str, str]) -> Dict:
        """
        Valida se schema do DataFrame corresponde ao esperado
        
        Args:
            df: DataFrame para validar
            expected_schema: {'column_name': 'expected_dtype'}
        
        Returns:
            Dict com métricas de schema
        """
        results = {}
        all_passed = True
        
        # Verifica colunas esperadas
        expected_cols = set(expected_schema.keys())
        actual_cols = set(df.columns)
        
        missing_cols = expected_cols - actual_cols
        extra_cols = actual_cols - expected_cols
        
        # Verifica tipos de dados
        type_mismatches = {}
        for col in expected_cols.intersection(actual_cols):
            expected_type = expected_schema[col]
            actual_type = str(df[col].dtype)
            
            if expected_type not in actual_type:
                type_mismatches[col] = {
                    'expected': expected_type,
                    'actual': actual_type
                }
        
        all_passed = (len(missing_cols) == 0 and 
                     len(extra_cols) == 0 and 
                     len(type_mismatches) == 0)
        
        return {
            'metric': 'schema',
            'passed': all_passed,
            'missing_columns': list(missing_cols),
            'extra_columns': list(extra_cols),
            'type_mismatches': type_mismatches,
            'expected_columns': len(expected_cols),
            'actual_columns': len(actual_cols),
            'status': 'PASS' if all_passed else 'FAIL',
            'timestamp': datetime.now().isoformat()
        }
    
    def run_quality_checks(self, 
                          df: pd.DataFrame,
                          layer: str = 'bronze',
                          config: Dict = None) -> Dict:
        """
        Executa todas as validações de qualidade com progresso a cada 15min
        
        Args:
            df: DataFrame para validar
            layer: Camada (bronze/silver/gold)
            config: Configuração de validações específicas
        
        Returns:
            Dict com resultados completos
        """
        print(f"\n Iniciando validações de qualidade - Layer: {layer.upper()}")
        print(f"[DADOS] Dataset: {len(df)} linhas x {len(df.columns)} colunas")
        
        # Configuração padrão
        if config is None:
            config = self._get_default_config(layer)
        
        # Inicializa rastreador de progresso
        total_steps = 6  # completeness, uniqueness, range, freshness, schema, report
        tracker = ProgressTracker(total_steps, interval_minutes=15)
        
        results = {
            'layer': layer,
            'dataset_info': {
                'rows': len(df),
                'columns': len(df.columns),
                'memory_mb': float(df.memory_usage(deep=True).sum() / 1024 / 1024)
            },
            'validations': {},
            'overall_score': 0.0,
            'passed': False,
            'timestamp': datetime.now().isoformat()
        }
        
        # 1. Completeness
        tracker.update("Validando completude (nulos)")
        if 'critical_columns' in config:
            results['validations']['completeness'] = self.validate_completeness(
                df, config['critical_columns']
            )
        
        # 2. Uniqueness
        tracker.update("Validando unicidade (duplicatas)")
        if 'unique_columns' in config:
            results['validations']['uniqueness'] = self.validate_uniqueness(
                df, config['unique_columns']
            )
        
        # 3. Range
        tracker.update("Validando ranges (valores permitidos)")
        if 'range_rules' in config:
            results['validations']['range'] = self.validate_range(
                df, config['range_rules']
            )
        
        # 4. Freshness
        tracker.update("Validando freshness (idade dos dados)")
        if 'timestamp_column' in config:
            results['validations']['freshness'] = self.validate_freshness(
                df, 
                config['timestamp_column'],
                config.get('max_age_hours', 24)
            )
        
        # 5. Schema
        tracker.update("Validando schema (estrutura)")
        if 'expected_schema' in config:
            results['validations']['schema'] = self.validate_schema(
                df, config['expected_schema']
            )
        
        # Calcula score geral
        scores = [v.get('score', 1.0 if v.get('passed', False) else 0.0) 
                 for v in results['validations'].values()]
        results['overall_score'] = float(np.mean(scores)) if scores else 0.0
        results['passed'] = results['overall_score'] >= self.quality_threshold
        
        # 6. Gera relatório
        tracker.update("Gerando relatório HTML")
        report_path = self.generate_quality_report(results, df, layer)
        results['report_path'] = str(report_path)
        
        # Salva histórico
        self._save_history(results, layer)
        
        # Alertas se necessário
        if self.enable_alerts and not results['passed']:
            self._trigger_alert(results, layer)
        
        self.last_results = results
        
        print(f"\n[OK] Validações concluídas!")
        print(f"[DADOS] Score geral: {results['overall_score']*100:.1f}%")
        print(f"[OBJETIVO] Status: {'[OK] PASS' if results['passed'] else '[ERRO] FAIL'}")
        print(f" Relatório: {report_path}")
        
        return results
    
    def _get_default_config(self, layer: str) -> Dict:
        """Retorna configuração padrão por layer"""
        base_config = {
            'bronze': {
                'critical_columns': ['ticker', 'timestamp', 'preco'],
                'unique_columns': [],  # Bronze pode ter duplicatas
                'timestamp_column': 'timestamp',
                'max_age_hours': 24,
                'range_rules': {
                    'preco': {'min': 0, 'max': 100000, 'allow_null': False},
                    'volume': {'min': 0, 'max': None, 'allow_null': True}
                }
            },
            'silver': {
                'critical_columns': ['ticker', 'timestamp', 'preco'],
                'unique_columns': [],  # Pode ter múltiplos ticks
                'timestamp_column': 'timestamp',
                'max_age_hours': 24,
                'range_rules': {
                    'preco': {'min': 0, 'max': 100000, 'allow_null': False},
                    'variacao_pct': {'min': -100, 'max': 100, 'allow_null': True}
                }
            },
            'gold': {
                'critical_columns': ['ticker', 'data', 'preco_medio'],
                'unique_columns': ['ticker'],  # Um registro por ticker no agregado
                'timestamp_column': 'data',
                'max_age_hours': 48,
                'range_rules': {
                    'preco_medio': {'min': 0, 'max': 100000, 'allow_null': False},
                    'volatilidade': {'min': 0, 'max': 100, 'allow_null': True}
                }
            }
        }
        
        return base_config.get(layer, base_config['bronze'])
    
    def generate_quality_report(self, results: Dict, 
                               df: pd.DataFrame,
                               layer: str) -> Path:
        """Gera relatório HTML de qualidade"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = self.reports_dir / f"quality_report_{layer}_{timestamp}.html"
        
        # CSS
        css = """
        <style>
            body { font-family: 'Segoe UI', Arial, sans-serif; margin: 20px; background: #f5f5f5; }
            .container { max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
            h1 { color: #ec0000; border-bottom: 3px solid #ec0000; padding-bottom: 10px; }
            h2 { color: #333; margin-top: 30px; border-left: 4px solid #ec0000; padding-left: 10px; }
            .metric-card { background: #f8f9fa; padding: 20px; margin: 15px 0; border-radius: 8px; border-left: 4px solid #ec0000; }
            .pass { color: #28a745; font-weight: bold; }
            .fail { color: #dc3545; font-weight: bold; }
            .score { font-size: 48px; font-weight: bold; text-align: center; margin: 20px 0; }
            .score.pass { color: #28a745; }
            .score.fail { color: #dc3545; }
            table { width: 100%; border-collapse: collapse; margin: 15px 0; }
            th { background: #ec0000; color: white; padding: 12px; text-align: left; }
            td { padding: 10px; border-bottom: 1px solid #ddd; }
            tr:hover { background: #f8f9fa; }
            .timestamp { color: #666; font-size: 0.9em; }
        </style>
        """
        
        # HTML
        html_parts = [
            "<!DOCTYPE html><html><head><meta charset='utf-8'>",
            "<title>Quality Report - {} - {}</title>".format(layer.upper(), timestamp),
            css,
            "</head><body><div class='container'>",
            "<h1>[DADOS] Data Quality Report - {}</h1>".format(layer.upper()),
            "<p class='timestamp'> {}</p>".format(datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
            
            # Overall Score
            "<div class='metric-card'>",
            "<div class='score {}'>".format('pass' if results['passed'] else 'fail'),
            "{:.1f}%".format(results['overall_score'] * 100),
            "</div>",
            "<p style='text-align: center; font-size: 18px;'>",
            "<span class='{}'>".format('pass' if results['passed'] else 'fail'),
            "[OK] QUALITY PASS" if results['passed'] else "[ERRO] QUALITY FAIL",
            "</span></p></div>",
            
            # Dataset Info
            "<h2> Dataset Information</h2>",
            "<table>",
            f"<tr><td><b>Rows</b></td><td>{results['dataset_info']['rows']:,}</td></tr>",
            f"<tr><td><b>Columns</b></td><td>{results['dataset_info']['columns']}</td></tr>",
            f"<tr><td><b>Memory (MB)</b></td><td>{results['dataset_info']['memory_mb']:.2f}</td></tr>",
            "</table>"
        ]
        
        # Validations
        for metric_name, metric_data in results['validations'].items():
            status_class = 'pass' if metric_data.get('passed', False) else 'fail'
            status_text = '[OK] PASS' if metric_data.get('passed', False) else '[ERRO] FAIL'
            
            html_parts.append(f"<h2> {metric_name.title()} Validation</h2>")
            html_parts.append("<div class='metric-card'>")
            html_parts.append(f"<p><b>Status:</b> <span class='{status_class}'>{status_text}</span></p>")
            
            # Score se disponível
            if 'score' in metric_data:
                html_parts.append(f"<p><b>Score:</b> {metric_data['score']*100:.1f}%</p>")
            
            # Detalhes específicos por métrica
            if metric_name == 'completeness' and 'column_stats' in metric_data:
                html_parts.append("<h3>Column Details:</h3><table>")
                html_parts.append("<tr><th>Column</th><th>Null Count</th><th>Null %</th><th>Critical</th><th>Status</th></tr>")
                for col, stats in metric_data['column_stats'].items():
                    html_parts.append(
                        f"<tr><td>{col}</td>"
                        f"<td>{stats['null_count']}</td>"
                        f"<td>{stats['null_percentage']:.2f}%</td>"
                        f"<td>{'Yes' if stats['is_critical'] else 'No'}</td>"
                        f"<td class=\"{'pass' if stats['status']=='PASS' else 'fail'}\">{stats['status']}</td></tr>"
                    )
                html_parts.append("</table>")
            
            html_parts.append("</div>")
        
        html_parts.extend(["</div></body></html>"])
        
        # Salva arquivo
        report_file.write_text('\n'.join(html_parts), encoding='utf-8')
        
        return report_file
    
    def _save_history(self, results: Dict, layer: str):
        """Salva histórico de qualidade"""
        history_file = self.history_dir / f"quality_history_{layer}.jsonl"
        
        # Linha para adicionar ao histórico
        history_entry = {
            'timestamp': results['timestamp'],
            'layer': layer,
            'overall_score': results['overall_score'],
            'passed': results['passed'],
            'rows': results['dataset_info']['rows']
        }
        
        # Append ao arquivo
        with open(history_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(history_entry) + '\n')
    
    def _trigger_alert(self, results: Dict, layer: str):
        """Dispara alerta quando qualidade falha"""
        alert_file = self.alerts_dir / f"alert_{layer}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        alert_data = {
            'timestamp': results['timestamp'],
            'layer': layer,
            'severity': 'HIGH' if results['overall_score'] < 0.8 else 'MEDIUM',
            'score': results['overall_score'],
            'threshold': self.quality_threshold,
            'failed_validations': [
                name for name, data in results['validations'].items()
                if not data.get('passed', False)
            ],
            'message': f"Data quality below threshold for {layer} layer"
        }
        
        alert_file.write_text(json.dumps(alert_data, indent=2), encoding='utf-8')
        
        print(f"\n ALERTA: Qualidade abaixo do threshold!")
        print(f"   Score: {results['overall_score']*100:.1f}% < {self.quality_threshold*100}%")
        print(f"   Alerta salvo: {alert_file}")
    
    def get_quality_history(self, layer: str, days: int = 7) -> pd.DataFrame:
        """Retorna histórico de qualidade dos últimos N dias"""
        history_file = self.history_dir / f"quality_history_{layer}.jsonl"
        
        if not history_file.exists():
            return pd.DataFrame()
        
        # Lê histórico
        history = []
        with open(history_file, 'r', encoding='utf-8') as f:
            for line in f:
                history.append(json.loads(line))
        
        df = pd.DataFrame(history)
        
        if len(df) == 0:
            return df
        
        # Filtra últimos N dias
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        cutoff = datetime.now() - timedelta(days=days)
        df = df[df['timestamp'] >= cutoff]
        
        return df.sort_values('timestamp')


if __name__ == "__main__":
    print("[TESTE] Testando Data Quality Checker...\n")
    
    # Cria dados de teste
    np.random.seed(42)
    test_data = pd.DataFrame({
        'ticker': np.random.choice(['PETR4', 'VALE3', 'ITUB4'], 100),
        'timestamp': pd.date_range(end=datetime.now(), periods=100, freq='1min'),
        'preco': np.random.uniform(20, 50, 100),
        'volume': np.random.randint(1000, 100000, 100)
    })
    
    # Adiciona alguns problemas para testar
    test_data.loc[5, 'preco'] = np.nan  # Nulo
    test_data.loc[10, 'preco'] = -5  # Valor inválido
    
    # Inicializa checker
    checker = DataQualityChecker(quality_threshold=0.90)
    
    # Roda validações
    results = checker.run_quality_checks(test_data, layer='bronze')
    
    print(f"\n[OK] Teste concluído!")
    print(f"[DADOS] Score: {results['overall_score']*100:.1f}%")
    print(f" Relatório: {results['report_path']}")
