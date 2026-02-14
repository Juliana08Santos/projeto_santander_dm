"""
SLA Monitor
===========

Monitors Service Level Agreements (SLAs) for the data pipeline:
- Latency: maximum execution time
- Throughput: minimum rows/second
- Quality: minimum quality score
- Availability: expected success rate

Author: Data Expert Pipeline
Date: 2026-02-14
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional


class SLAMonitor:
    """
    Monitora SLAs (Service Level Agreements) do pipeline.
    
    SLAs monitorados:
    - Latência: tempo máximo de execução
    - Throughput: linhas/segundo mínimo
    - Qualidade: score mínimo de qualidade
    - Disponibilidade: % de sucesso esperado
    """

    def __init__(self, sla_config_file: str = "data/sla_config.json"):
        self.config_file = Path(sla_config_file)
        self.slas = self._load_or_create_config()
        self.violations_file = Path("data/sla_violations.jsonl")
        self.violations_file.parent.mkdir(parents=True, exist_ok=True)

    def _load_or_create_config(self) -> Dict:
        """Carrega ou cria configuração de SLAs."""
        if self.config_file.exists():
            with open(self.config_file, "r", encoding="utf-8") as f:
                return json.load(f)
        else:
            # SLAs padrão
            default_slas = {
                "bronze_ingestion": {
                    "max_latency_seconds": 300,  # 5 minutos
                    "min_throughput": 1000,  # linhas/s
                    "min_success_rate": 0.95,  # 95%
                },
                "silver_processing": {
                    "max_latency_seconds": 600,  # 10 minutos
                    "min_throughput": 500,
                    "min_data_quality": 0.90,  # 90%
                },
                "gold_aggregation": {
                    "max_latency_seconds": 300,
                    "min_data_quality": 0.95,  # 95%
                },
                "end_to_end": {
                    "max_latency_seconds": 1200,  # 20 minutos
                    "min_success_rate": 0.98,  # 98%
                },
            }

            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(default_slas, f, indent=2)

            return default_slas

    def check_latency(
        self, pipeline_name: str, execution_time_seconds: float
    ) -> tuple[bool, Optional[str]]:
        """
        Verifica SLA de latência.
        
        Returns:
            (passou_sla: bool, mensagem_violacao: str)
        """
        if pipeline_name not in self.slas:
            return True, None

        max_latency = self.slas[pipeline_name].get("max_latency_seconds")
        if max_latency and execution_time_seconds > max_latency:
            violation = (
                f"SLA VIOLADO: {pipeline_name} levou {execution_time_seconds:.1f}s "
                f"(max: {max_latency}s)"
            )
            self._log_violation(pipeline_name, "latency", execution_time_seconds, max_latency)
            return False, violation

        return True, None

    def check_throughput(
        self, pipeline_name: str, rows_processed: int, time_seconds: float
    ) -> tuple[bool, Optional[str]]:
        """Verifica SLA de throughput."""
        if pipeline_name not in self.slas:
            return True, None

        min_throughput = self.slas[pipeline_name].get("min_throughput")
        if min_throughput and time_seconds > 0:
            actual_throughput = rows_processed / time_seconds

            if actual_throughput < min_throughput:
                violation = (
                    f"SLA VIOLADO: {pipeline_name} throughput {actual_throughput:.0f} linhas/s "
                    f"(min: {min_throughput} linhas/s)"
                )
                self._log_violation(
                    pipeline_name, "throughput", actual_throughput, min_throughput
                )
                return False, violation

        return True, None

    def check_quality(
        self, pipeline_name: str, quality_score: float
    ) -> tuple[bool, Optional[str]]:
        """Verifica SLA de qualidade de dados."""
        if pipeline_name not in self.slas:
            return True, None

        min_quality = self.slas[pipeline_name].get("min_data_quality")
        if min_quality and quality_score < min_quality:
            violation = (
                f"SLA VIOLADO: {pipeline_name} qualidade {quality_score:.1%} "
                f"(min: {min_quality:.1%})"
            )
            self._log_violation(pipeline_name, "quality", quality_score, min_quality)
            return False, violation

        return True, None

    def _log_violation(
        self, pipeline: str, metric: str, actual: float, expected: float
    ):
        """Registra violação de SLA."""
        violation = {
            "timestamp": datetime.now().isoformat(),
            "pipeline": pipeline,
            "metric": metric,
            "actual": actual,
            "expected": expected,
            "severity": self._calculate_severity(actual, expected),
        }

        with open(self.violations_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(violation) + "\n")

    def _calculate_severity(self, actual: float, expected: float) -> str:
        """Calcula severidade da violação."""
        ratio = actual / expected if expected > 0 else 0

        if ratio < 0.5 or ratio > 2.0:
            return "critical"
        elif ratio < 0.8 or ratio > 1.5:
            return "high"
        else:
            return "medium"

    def get_recent_violations(self, hours: int = 24) -> List[Dict]:
        """Retorna violações recentes."""
        if not self.violations_file.exists():
            return []

        violations = []
        cutoff = datetime.now() - timedelta(hours=hours)

        with open(self.violations_file, "r", encoding="utf-8") as f:
            for line in f:
                violation = json.loads(line)
                violation_time = datetime.fromisoformat(violation["timestamp"])
                if violation_time >= cutoff:
                    violations.append(violation)

        return violations
