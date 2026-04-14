"""
Pipeline Orchestrator - Coordena execucao ETL completa

Orquestra o fluxo Kafka -> Bronze -> Silver -> Gold com:
- Logging estruturado
- Validacao de dados
- Profiling de performance
- Integração com observabilidade
"""
import time
from datetime import datetime
from typing import Optional, Dict, Any, List, Union
import uuid

from src.config.settings import (
    KafkaConfig, 
    MinIOConfig, 
    ObservabilityConfig, 
    PipelineConfig
)
from src.pipeline.kafka_client import KafkaClient
from src.pipeline.minio_client import MinIOClient
from src.pipeline.processors import BronzeProcessor, SilverProcessor, GoldProcessor
from src.utils import get_logger, set_correlation_id, log_execution_time
from src.utils.validation import DataValidator
from src.utils.performance import PerformanceProfiler

logger = get_logger(__name__)

# ===== CONSTANTES =====
REPORT_SEPARATOR = "=" * 70
CORRELATION_ID_LENGTH = 8
TOP_VOLATILE_STOCKS_COUNT = 3
PROGRESS_LOG_BATCH_SIZE = 1000


class PipelineOrchestrator:
    """
    Orquestrador ETL para processamento Kafka -> MinIO.
    
    Coordena a execucao do pipeline em 3 camadas:
    - Bronze: Ingestao de dados brutos
    - Silver: Limpeza e validacao
    - Gold: Agregacoes e metricas de negocio
    
    Example:
        orchestrator = PipelineOrchestrator()
        orchestrator.execute_complete_pipeline()
    """
    
    def __init__(
        self,
        kafka_client: Optional[KafkaClient] = None,
        minio_client: Optional[MinIOClient] = None,
        fail_on_validation: bool = False
    ):
        self.kafka_client = kafka_client or KafkaClient()
        self.minio_client = minio_client or MinIOClient()
        self.fail_on_validation = fail_on_validation
        
        self.exporter = None
        self.profiler = PerformanceProfiler()
        self.validator = DataValidator(fail_on_error=fail_on_validation)
        
        # Instanciar processors (não são mais @staticmethod)
        self.bronze_processor = BronzeProcessor()
        self.silver_processor = SilverProcessor()
        self.gold_processor = GoldProcessor()
        
        self.correlation_id = self._generate_correlation_id()
        set_correlation_id(logger, self.correlation_id)
        
        self._log_initialization()
        
        if ObservabilityConfig.ENABLED:
            self._initialize_observability()
    
    def _generate_correlation_id(self) -> str:
        """Gera ID unico para rastreamento distribuido."""
        return str(uuid.uuid4())[:CORRELATION_ID_LENGTH]
    
    def _log_initialization(self) -> None:
        """Registra inicializacao do orchestrador."""
        logger.info(
            "Pipeline orchestrator initialized",
            extra={'extra_data': {
                'correlation_id': self.correlation_id,
                'fail_on_validation': self.fail_on_validation
            }}
        )
    
    def _initialize_observability(self) -> None:
        """Inicializa exportador de metricas Prometheus."""
        try:
            from src.observability.prometheus_exporter import ObservabilityExporter
            self.exporter = ObservabilityExporter(
                port=ObservabilityConfig.PROMETHEUS_PORT
            )
            self.exporter.start()
            
            logger.info(
                "Observability exporter started",
                extra={'extra_data': {
                    'metrics_url': self._get_metrics_url()
                }}
            )
        except ImportError:
            logger.warning("Observability module not available")
        except Exception:
            logger.error("Failed to start observability", exc_info=True)
    
    def _get_metrics_url(self) -> str:
        """Retorna URL do endpoint de metricas."""
        return f'http://localhost:{ObservabilityConfig.PROMETHEUS_PORT}/metrics'
    
    @log_execution_time(logger)
    def execute_complete_pipeline(self) -> None:
        """
        Executa pipeline ETL completo com observabilidade.
        
        Fluxo de execucao:
        1. Conecta infraestrutura (Kafka, MinIO)
        2. Consome mensagens do Kafka
        3. Processa camada Bronze (dados brutos)
        4. Processa camada Silver (dados limpos)
        5. Processa camada Gold (agregacoes)
        6. Gera relatorio de performance
        
        Raises:
            Exception: Em caso de falha em qualquer etapa
        """
        self._log_pipeline_start()
        self._print_pipeline_header()
        
        try:
            self._execute_pipeline_stages()
        except Exception as e:
            self._handle_pipeline_error(e)
            raise
        finally:
            self._cleanup_connections()
    
    def _log_pipeline_start(self) -> None:
        """Registra inicio da execucao do pipeline."""
        logger.info(
            "Starting pipeline execution",
            extra={'extra_data': {'correlation_id': self.correlation_id}}
        )
    
    def _print_pipeline_header(self) -> None:
        """Exibe cabecalho do pipeline no console."""
        print(REPORT_SEPARATOR)
        print("  PIPELINE KAFKA -> MINIO (BRONZE -> SILVER -> GOLD)")
        print(REPORT_SEPARATOR)
        print(f"\n{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"[ID] Correlation: {self.correlation_id}\n")
    
    def _execute_pipeline_stages(self) -> None:
        """Executa todas as etapas do pipeline."""
        self._stage_connect_infrastructure()
        kafka_result = self._stage_consume_kafka()
        
        if not kafka_result['messages']:
            self._handle_empty_kafka_topic()
            return
        
        execution_date = self._get_execution_date()
        
        bronze_meta = self._stage_process_bronze(
            kafka_result['messages'], execution_date
        )
        silver_meta = self._stage_process_silver(
            bronze_meta['df'], execution_date
        )
        gold_meta = self._stage_process_gold(
            silver_meta['df'], execution_date
        )
        
        self._generate_final_report(kafka_result, bronze_meta, silver_meta, gold_meta)
        self._log_pipeline_completion(kafka_result)
    
    def _get_execution_date(self) -> str:
        """Retorna data de execucao no formato configurado."""
        return datetime.now().strftime(PipelineConfig.EXECUTION_DATE_FORMAT)
    
    def _handle_empty_kafka_topic(self) -> None:
        """Trata cenario onde topico Kafka esta vazio."""
        logger.warning("No messages in Kafka topic")
        print("\n[AVISO] Nenhuma mensagem encontrada no topico!")
    
    def _handle_pipeline_error(self, error: Exception) -> None:
        """Trata erros durante execucao do pipeline."""
        logger.error(
            "Pipeline execution failed",
            extra={'extra_data': {'correlation_id': self.correlation_id}},
            exc_info=True
        )
        
        print(f"\n[ERRO] Falha no pipeline: {error}")
        
        if self.exporter:
            self.exporter.record_pipeline_error(type(error).__name__)
    
    def _cleanup_connections(self) -> None:
        """Fecha conexoes graciosamente."""
        logger.debug("Closing pipeline connections")
        self.kafka_client.close()
    
    def _log_pipeline_completion(self, kafka_result: Dict[str, Any]) -> None:
        """Registra conclusao bem-sucedida do pipeline."""
        report = self.profiler.generate_report()
        logger.info(
            "Pipeline completed successfully",
            extra={'extra_data': {
                'correlation_id': self.correlation_id,
                'total_records': kafka_result['count'],
                'duration_seconds': report['total_duration_seconds']
            }}
        )
    
    def _stage_connect_infrastructure(self) -> None:
        """Etapa 1: Conecta a infraestrutura (Kafka e MinIO)."""
        print("[1/6] Conectando a infraestrutura...\n")
        
        with self.profiler.stage("infrastructure_connect"):
            self._connect_minio()
            self._connect_kafka()
    
    def _connect_minio(self) -> None:
        """Estabelece conexao com MinIO e garante buckets existem."""
        print(f"[STORAGE] MinIO: {MinIOConfig.ENDPOINT}")
        self.minio_client.connect()
        self.minio_client.ensure_buckets(MinIOConfig.get_buckets())
    
    def _connect_kafka(self) -> None:
        """Estabelece conexao com Kafka broker."""
        print(f"\n[STREAM] Kafka: {KafkaConfig.BOOTSTRAP_SERVERS}")
        print(f"[TOPIC] {KafkaConfig.TOPIC}")
        self.kafka_client.connect()
    
    def _stage_consume_kafka(self) -> Dict[str, Union[List[Dict[str, Any]], int, float]]:
        """Etapa 2: Consome mensagens do Kafka."""
        print("\n[2/6] Consumindo mensagens do Kafka...")
        
        with self.profiler.stage("kafka_consume"):
            result = self._consume_kafka_messages()
            self._record_kafka_throughput(result)
        
        self._print_kafka_consumption_summary(result)
        return result
    
    def _consume_kafka_messages(self) -> Dict[str, Union[List[Dict[str, Any]], int, float]]:
        """Consome mensagens com callback para metricas."""
        def kafka_callback(message):
            if self.exporter:
                self.exporter.record_kafka_message(
                    KafkaConfig.TOPIC, 
                    len(str(message.value))
                )
        
        return self.kafka_client.consume_messages(callback=kafka_callback)
    
    def _record_kafka_throughput(self, result: Dict[str, Any]) -> None:
        """Registra throughput do Kafka no profiler."""
        self.profiler.record_throughput(
            records=result['count'],
            bytes=result.get('bytes_consumed', 0)
        )
    
    def _print_kafka_consumption_summary(self, result: Dict[str, Any]) -> None:
        """Exibe resumo do consumo Kafka."""
        print(
            f"[OK] {result['count']:,} mensagens em "
            f"{result['duration']:.2f}s"
        )
    
    def _stage_process_bronze(self, messages: List[Dict[str, Any]], execution_date: str) -> Dict[str, Any]:
        """
        Etapa 3: Processa camada Bronze (ingestao de dados brutos).
        
        Args:
            messages: Mensagens brutas do Kafka
            execution_date: Data de particao (formato: YYYY-MM-DD)
            
        Returns:
            Metadata contendo DataFrame, info de upload e duracao
        """
        logger.info(
            "Processing Bronze layer", 
            extra={'extra_data': {'record_count': len(messages)}}
        )
        print("\n[3/6] Camada Bronze (raw)...")
        
        with self.profiler.stage("bronze_processing"):
            start = time.time()
            
            df_bronze, parquet_buffer = self.bronze_processor.process(
                messages, execution_date
            )
            
            self._validate_bronze_data(df_bronze)
            upload_meta = self._upload_bronze_to_minio(
                df_bronze, parquet_buffer, execution_date
            )
            
            duration = time.time() - start
            self._record_bronze_metrics(df_bronze, upload_meta, duration)
            self._print_bronze_summary(df_bronze, upload_meta)
            
            return {'df': df_bronze, 'meta': upload_meta, 'duration': duration}
    
    def _validate_bronze_data(self, df: Any) -> None:
        """Valida dados Bronze (nao-bloqueante)."""
        validation_result = self.validator.validate_bronze(df)
        
        if not self.validator.all_passed():
            logger.warning(
                "Bronze validation warnings",
                extra={'extra_data': {'validation': validation_result}}
            )
    
    def _upload_bronze_to_minio(
        self, 
        df: Any, 
        buffer: Any, 
        execution_date: str
    ) -> Dict[str, Any]:
        """Faz upload dos dados Bronze para MinIO com metadata."""
        object_name = f"bronze/dt={execution_date}/raw_data.parquet"
        metadata = self._build_bronze_metadata(df, execution_date)
        
        return self.minio_client.upload_parquet(
            MinIOConfig.BUCKET_BRONZE,
            object_name,
            buffer,
            metadata=metadata
        )
    
    def _build_bronze_metadata(self, df: Any, execution_date: str) -> Dict[str, str]:
        """Constroi metadata para objeto Bronze."""
        return {
            'layer': 'bronze',
            'execution_date': execution_date,
            'correlation_id': self.correlation_id,
            'record_count': str(len(df))
        }
    
    def _record_bronze_metrics(
        self, 
        df: Any, 
        upload_meta: Dict[str, Any], 
        duration: float
    ) -> None:
        """Registra metricas da camada Bronze."""
        self.profiler.record_throughput(
            records=len(df), 
            bytes=upload_meta['size_bytes']
        )
        
        if self.exporter:
            self.exporter.record_pipeline_processing(
                'bronze', len(df), duration
            )
        
        logger.info(
            "Bronze layer processed",
            extra={'extra_data': {
                'rows': len(df),
                'size_kb': upload_meta['size_kb'],
                'path': upload_meta['path'],
                'duration_seconds': round(duration, 2)
            }}
        )
    
    def _print_bronze_summary(self, df: Any, upload_meta: Dict[str, Any]) -> None:
        """Exibe resumo do processamento Bronze."""
        print(f"[OK] Bronze: {upload_meta['path']}")
        print(
            f"   Rows: {len(df):,}, "
            f"Size: {upload_meta['size_kb']:.2f} KB"
        )
    
    def _stage_process_silver(
        self, 
        df_bronze: Any, 
        execution_date: str
    ) -> Dict[str, Any]:
        """Etapa 4: Processa camada Silver (limpeza e validacao)."""
        print("\n[4/6] Camada Silver (clean)...")
        
        with self.profiler.stage("silver_processing"):
            start = time.time()
            
            df_silver, parquet_buffer, quality = self.silver_processor.process(df_bronze)
            
            upload_meta = self._upload_silver_to_minio(
                parquet_buffer, execution_date
            )
            
            duration = time.time() - start
            self._record_silver_metrics(df_silver, quality, duration)
            self._print_silver_summary(df_silver, upload_meta, quality)
            
            return {
                'df': df_silver, 
                'meta': upload_meta, 
                'quality': quality, 
                'duration': duration
            }
    
    def _upload_silver_to_minio(self, buffer: Any, execution_date: str) -> Dict[str, Any]:
        """Faz upload dos dados Silver para MinIO."""
        object_name = f"silver/dt={execution_date}/clean_data.parquet"
        return self.minio_client.upload_parquet(
            MinIOConfig.BUCKET_SILVER,
            object_name,
            buffer
        )
    
    def _record_silver_metrics(
        self, 
        df: Any, 
        quality: Dict[str, Any], 
        duration: float
    ) -> None:
        """Registra metricas da camada Silver."""
        if self.exporter:
            self.exporter.record_data_quality(
                valid=quality['valid_rows'],
                invalid=quality['invalid_rows'],
                nulls=quality['nulls']
            )
            self.exporter.record_pipeline_processing(
                'silver', len(df), duration
            )
    
    def _print_silver_summary(
        self, 
        df: Any, 
        upload_meta: Dict[str, Any], 
        quality: Dict[str, Any]
    ) -> None:
        """Exibe resumo do processamento Silver."""
        print(f"[OK] Silver: {upload_meta['path']}")
        print(
            f"   Rows: {len(df):,}, "
            f"Size: {upload_meta['size_kb']:.2f} KB"
        )
        print(f"   Quality: {quality['quality_score']:.2f}%")
    
    def _stage_process_gold(
        self, 
        df_silver: Any, 
        execution_date: str
    ) -> Dict[str, Any]:
        """Etapa 5: Processa camada Gold (agregacoes de negocio)."""
        print("\n[5/6] Camada Gold (aggregated)...")
        
        with self.profiler.stage("gold_processing"):
            start = time.time()
            
            price_col = self.silver_processor._detect_price_column(df_silver)
            df_gold, parquet_buffer = self.gold_processor.process(
                df_silver, price_col, execution_date
            )
            
            upload_meta = self._upload_gold_to_minio(
                parquet_buffer, execution_date
            )
            
            duration = time.time() - start
            self._record_gold_metrics(df_gold, duration)
            self._print_gold_summary(df_gold, upload_meta)
            
            return {'df': df_gold, 'meta': upload_meta, 'duration': duration}
    
    def _upload_gold_to_minio(self, buffer: Any, execution_date: str) -> Dict[str, Any]:
        """Faz upload dos dados Gold para MinIO."""
        object_name = f"gold/dt={execution_date}/volatility.parquet"
        return self.minio_client.upload_parquet(
            MinIOConfig.BUCKET_GOLD,
            object_name,
            buffer
        )
    
    def _record_gold_metrics(self, df: Any, duration: float) -> None:
        """Registra metricas da camada Gold."""
        if not self.exporter:
            return
        
        self.exporter.record_pipeline_processing('gold', len(df), duration)
        
        for _, row in df.head(TOP_VOLATILE_STOCKS_COUNT).iterrows():
            self.exporter.record_stock_metrics(
                ticker=row['ticker'],
                price=row['preco_medio'],
                volume=row['volume_total'],
                volatility=row['volatilidade'] / 100
            )
    
    def _print_gold_summary(self, df: Any, upload_meta: Dict[str, Any]) -> None:
        """Exibe resumo do processamento Gold."""
        print(f"[OK] Gold: {upload_meta['path']}")
        print(
            f"   Tickers: {len(df)}, "
            f"Size: {upload_meta['size_kb']:.2f} KB"
        )
    
    def _generate_final_report(
        self,
        kafka_result: Dict[str, Any],
        bronze_meta: Dict[str, Any],
        silver_meta: Dict[str, Any],
        gold_meta: Dict[str, Any]
    ) -> None:
        """Etapa 6: Gera relatorio final de execucao."""
        print("\n[6/6] Resumo final...")
        
        self._print_execution_summary(
            kafka_result, bronze_meta, silver_meta, gold_meta
        )
        self._print_storage_summary(bronze_meta, silver_meta, gold_meta)
        self._print_top_volatile_stocks(gold_meta['df'])
        self._print_access_info()
        
        self.profiler.print_report()
    
    def _print_execution_summary(
        self,
        kafka_result: Dict[str, Any],
        bronze_meta: Dict[str, Any],
        silver_meta: Dict[str, Any],
        gold_meta: Dict[str, Any]
    ) -> None:
        """Exibe resumo da execucao."""
        print(f"\n{REPORT_SEPARATOR}")
        print("  PIPELINE COMPLETO!")
        print(REPORT_SEPARATOR)
        print(f"\n[TOTAL] {kafka_result['count']:,} registros processados")
        print(
            f"[VALIDOS] {silver_meta['quality']['valid_rows']:,} "
            f"({silver_meta['quality']['quality_score']:.2f}%)"
        )
    
    def _print_storage_summary(
        self,
        bronze_meta: Dict[str, Any],
        silver_meta: Dict[str, Any],
        gold_meta: Dict[str, Any]
    ) -> None:
        """Exibe resumo de storage."""
        total_size = (
            bronze_meta['meta']['size_kb'] + 
            silver_meta['meta']['size_kb'] + 
            gold_meta['meta']['size_kb']
        )
        
        print(f"\n[STORAGE] MinIO:")
        print(f"   Bronze: {bronze_meta['meta']['size_kb']:.2f} KB")
        print(f"   Silver: {silver_meta['meta']['size_kb']:.2f} KB")
        print(f"   Gold:   {gold_meta['meta']['size_kb']:.2f} KB")
        print(f"   Total:  {total_size:.2f} KB")
    
    def _print_top_volatile_stocks(self, df_gold: Any) -> None:
        """Exibe top acoes volateis."""
        print(f"\n[TOP {TOP_VOLATILE_STOCKS_COUNT}] Acoes mais volateis:")
        
        for i, row in df_gold.head(TOP_VOLATILE_STOCKS_COUNT).iterrows():
            print(
                f"   {i+1}. {row['ticker']}: {row['volatilidade']:.2f}% "
                f"(media R$ {row['preco_medio']:.2f})"
            )
    
    def _print_access_info(self) -> None:
        """Exibe informacoes de acesso."""
        print(f"\n{REPORT_SEPARATOR}")
        print("Acesse MinIO: http://localhost:9001")
        print("User: minioadmin / Pass: minioadmin")
        print(f"{REPORT_SEPARATOR}\n")
    
    # Alias para compatibilidade retroativa
    def run(self) -> None:
        """
        Alias para execute_complete_pipeline().
        Mantido para compatibilidade com codigo existente.
        """
        return self.execute_complete_pipeline()
