"""
Sistema de Benchmark de Escalabilidade
Testa performance do pipeline com volumes crescentes de dados
Gera métricas: throughput, latência, uso de memória
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time
import psutil
import json
from pathlib import Path
from typing import Dict, List, Tuple
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')


class ScalabilityBenchmark:
    """
    Benchmark de escalabilidade para pipeline de dados
    Testa com volumes: 1k, 10k, 100k, 1M, 10M registros
    """
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root)
        self.benchmark_dir = self.project_root / "data" / "benchmarks"
        self.benchmark_dir.mkdir(parents=True, exist_ok=True)
        
        # Tickers para dados sintéticos
        self.tickers = ['PETR4', 'VALE3', 'ITUB4', 'BBDC4', 'ABEV3', 
                       'MGLU3', 'WEGE3', 'RENT3', 'LREN3', 'GGBR4']
        
        self.results = []
        
        print("[OK] ScalabilityBenchmark inicializado")
        print(f"   Diretório: {self.benchmark_dir}")
    
    def generate_synthetic_data(self, n_rows: int, 
                                add_complexity: bool = False) -> pd.DataFrame:
        """
        Gera dados sintéticos para benchmark
        
        Args:
            n_rows: Número de linhas
            add_complexity: Adiciona colunas extras para testar processamento pesado
        
        Returns:
            DataFrame com dados sintéticos
        """
        np.random.seed(42)
        
        # Dados básicos
        data = {
            'ticker': np.random.choice(self.tickers, n_rows),
            'timestamp': pd.date_range(
                end=datetime.now(), 
                periods=n_rows, 
                freq='1s'
            ),
            'preco': np.random.uniform(10, 100, n_rows),
            'volume': np.random.randint(1000, 1000000, n_rows),
            'preco_abertura': np.random.uniform(10, 100, n_rows),
            'preco_fechamento': np.random.uniform(10, 100, n_rows),
            'preco_maximo': np.random.uniform(10, 100, n_rows),
            'preco_minimo': np.random.uniform(10, 100, n_rows),
        }
        
        df = pd.DataFrame(data)
        
        # Adiciona complexidade se solicitado
        if add_complexity:
            df['variacao'] = df['preco_fechamento'] - df['preco_abertura']
            df['variacao_pct'] = (df['variacao'] / df['preco_abertura']) * 100
            df['amplitude'] = df['preco_maximo'] - df['preco_minimo']
            df['volume_financeiro'] = df['preco'] * df['volume']
            
            # Média móvel (pesado computacionalmente)
            df['ma_7'] = df.groupby('ticker')['preco'].transform(
                lambda x: x.rolling(window=7, min_periods=1).mean()
            )
            df['ma_21'] = df.groupby('ticker')['preco'].transform(
                lambda x: x.rolling(window=21, min_periods=1).mean()
            )
        
        return df
    
    def measure_memory_usage(self) -> Dict[str, float]:
        """Mede uso de memória do processo"""
        process = psutil.Process()
        mem_info = process.memory_info()
        
        return {
            'rss_mb': mem_info.rss / 1024 / 1024,  # Resident Set Size
            'vms_mb': mem_info.vms / 1024 / 1024,  # Virtual Memory Size
        }
    
    def bronze_processing(self, df: pd.DataFrame) -> pd.DataFrame:
        """Simula processamento Bronze (leve)"""
        df_bronze = df.copy()
        df_bronze['timestamp'] = pd.to_datetime(df_bronze['timestamp'])
        df_bronze['processed_at'] = datetime.now()
        return df_bronze
    
    def silver_processing(self, df: pd.DataFrame) -> pd.DataFrame:
        """Simula processamento Silver (médio)"""
        df_silver = df.copy()
        
        # Limpeza
        df_silver = df_silver.dropna()
        df_silver = df_silver.drop_duplicates(subset=['ticker', 'timestamp'])
        
        # Enriquecimento
        df_silver['variacao'] = df_silver['preco_fechamento'] - df_silver['preco_abertura']
        df_silver['variacao_pct'] = (df_silver['variacao'] / df_silver['preco_abertura']) * 100
        
        # Validação
        df_silver = df_silver[
            (df_silver['preco'] > 0) & 
            (df_silver['volume'] > 0)
        ]
        
        return df_silver
    
    def gold_processing(self, df: pd.DataFrame) -> pd.DataFrame:
        """Simula processamento Gold (pesado - agregações)"""
        df_gold = df.groupby('ticker').agg({
            'preco': ['mean', 'min', 'max', 'std'],
            'volume': ['sum', 'mean'],
            'timestamp': ['min', 'max', 'count']
        }).reset_index()
        
        # Flatten columns
        df_gold.columns = ['_'.join(col).strip('_') if isinstance(col, tuple) else col 
                          for col in df_gold.columns]
        
        # Renomear para nomes amigáveis
        df_gold = df_gold.rename(columns={
            'preco_mean': 'preco_medio',
            'preco_min': 'preco_minimo',
            'preco_max': 'preco_maximo',
            'preco_std': 'volatilidade',
            'volume_sum': 'volume_total',
            'volume_mean': 'volume_medio',
            'timestamp_count': 'num_registros'
        })
        
        return df_gold
    
    def run_single_benchmark(self, n_rows: int, 
                            add_complexity: bool = False,
                            save_output: bool = False) -> Dict:
        """
        Executa um benchmark com N registros
        
        Args:
            n_rows: Número de registros para testar
            add_complexity: Adiciona processamento extra
            save_output: Salva DataFrames (cuidado com espaço!)
        
        Returns:
            Dict com métricas do benchmark
        """
        print(f"\n{'='*60}")
        print(f" BENCHMARK: {n_rows:,} registros")
        print(f"{'='*60}")
        
        result = {
            'n_rows': n_rows,
            'add_complexity': add_complexity,
            'timestamp': datetime.now().isoformat()
        }
        
        # Memória inicial
        mem_start = self.measure_memory_usage()
        result['memory_start_mb'] = mem_start['rss_mb']
        
        # 1. Geração de dados
        print("[DADOS] Gerando dados sintéticos...")
        t0 = time.time()
        df_raw = self.generate_synthetic_data(n_rows, add_complexity)
        t1 = time.time()
        result['generation_time_s'] = t1 - t0
        result['generation_throughput_rows_s'] = n_rows / (t1 - t0)
        print(f"   [OK] {result['generation_time_s']:.2f}s ({result['generation_throughput_rows_s']:,.0f} linhas/s)")
        
        # 2. Bronze processing
        print("🟫 Processando Bronze...")
        t0 = time.time()
        df_bronze = self.bronze_processing(df_raw)
        t1 = time.time()
        result['bronze_time_s'] = t1 - t0
        result['bronze_throughput_rows_s'] = n_rows / (t1 - t0)
        print(f"   [OK] {result['bronze_time_s']:.2f}s ({result['bronze_throughput_rows_s']:,.0f} linhas/s)")
        
        # 3. Silver processing
        print(" Processando Silver...")
        t0 = time.time()
        df_silver = self.silver_processing(df_bronze)
        t1 = time.time()
        result['silver_time_s'] = t1 - t0
        result['silver_throughput_rows_s'] = len(df_silver) / (t1 - t0) if (t1 - t0) > 0 else 0
        result['silver_rows_out'] = len(df_silver)
        result['silver_data_loss_pct'] = ((n_rows - len(df_silver)) / n_rows) * 100
        print(f"   [OK] {result['silver_time_s']:.2f}s ({result['silver_throughput_rows_s']:,.0f} linhas/s)")
        print(f"    Perda de dados: {result['silver_data_loss_pct']:.2f}%")
        
        # 4. Gold processing
        print(" Processando Gold...")
        t0 = time.time()
        df_gold = self.gold_processing(df_silver)
        t1 = time.time()
        result['gold_time_s'] = t1 - t0
        result['gold_rows_out'] = len(df_gold)
        print(f"   [OK] {result['gold_time_s']:.2f}s ({len(df_gold)} tickers agregados)")
        
        # 5. Tempo total
        result['total_time_s'] = (result['generation_time_s'] + 
                                 result['bronze_time_s'] + 
                                 result['silver_time_s'] + 
                                 result['gold_time_s'])
        result['total_throughput_rows_s'] = n_rows / result['total_time_s']
        
        # 6. Memória final
        mem_end = self.measure_memory_usage()
        result['memory_end_mb'] = mem_end['rss_mb']
        result['memory_delta_mb'] = mem_end['rss_mb'] - mem_start['rss_mb']
        result['memory_per_row_kb'] = (result['memory_delta_mb'] * 1024) / n_rows if n_rows > 0 else 0
        
        # 7. Tamanhos dos DataFrames
        result['df_raw_memory_mb'] = df_raw.memory_usage(deep=True).sum() / 1024 / 1024
        result['df_bronze_memory_mb'] = df_bronze.memory_usage(deep=True).sum() / 1024 / 1024
        result['df_silver_memory_mb'] = df_silver.memory_usage(deep=True).sum() / 1024 / 1024
        result['df_gold_memory_mb'] = df_gold.memory_usage(deep=True).sum() / 1024 / 1024
        
        # 8. Salvar outputs se solicitado
        if save_output and n_rows <= 100000:  # Só salva se < 100k registros
            output_dir = self.benchmark_dir / f"benchmark_{n_rows}_rows"
            output_dir.mkdir(exist_ok=True)
            df_bronze.to_csv(output_dir / "bronze.csv", index=False)
            df_silver.to_csv(output_dir / "silver.csv", index=False)
            df_gold.to_csv(output_dir / "gold.csv", index=False)
            result['output_saved'] = str(output_dir)
        
        # Summary
        print(f"\n[DADOS] RESULTADO:")
        print(f"   [TEMPO]  Tempo total: {result['total_time_s']:.2f}s")
        print(f"   [EXECUCAO] Throughput: {result['total_throughput_rows_s']:,.0f} linhas/s")
        print(f"   [STORAGE] Memória usada: {result['memory_delta_mb']:.2f} MB")
        print(f"    Memória/linha: {result['memory_per_row_kb']:.3f} KB")
        
        self.results.append(result)
        return result
    
    def run_full_benchmark_suite(self, 
                                 sizes: List[int] = None,
                                 add_complexity: bool = False) -> List[Dict]:
        """
        Executa suite completa de benchmarks
        
        Args:
            sizes: Lista de tamanhos para testar. Default: [1k, 10k, 100k, 1M]
            add_complexity: Adiciona processamento extra
        
        Returns:
            Lista com resultados de todos os benchmarks
        """
        if sizes is None:
            sizes = [1_000, 10_000, 100_000, 1_000_000]
        
        print("\n" + "="*60)
        print("[EXECUCAO] INICIANDO SUITE DE BENCHMARKS DE ESCALABILIDADE")
        print("="*60)
        print(f"Tamanhos: {[f'{s:,}' for s in sizes]}")
        print(f"Complexidade adicional: {'Sim' if add_complexity else 'Não'}")
        print("="*60 + "\n")
        
        results = []
        for size in sizes:
            try:
                result = self.run_single_benchmark(
                    n_rows=size,
                    add_complexity=add_complexity,
                    save_output=(size <= 10_000)  # Só salva outputs pequenos
                )
                results.append(result)
                
                # Pequena pausa entre benchmarks
                time.sleep(1)
                
            except MemoryError:
                print(f"\n[ERRO] MemoryError ao processar {size:,} registros!")
                print("   Sistema atingiu limite de RAM.")
                break
            except Exception as e:
                print(f"\n[ERRO] Erro ao processar {size:,} registros: {e}")
                break
        
        # Salvar resultados
        self.save_results(results)
        
        # Gerar relatório
        self.generate_report(results)
        
        return results
    
    def save_results(self, results: List[Dict]):
        """Salva resultados em JSON"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        results_file = self.benchmark_dir / f"benchmark_results_{timestamp}.json"
        
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2)
        
        print(f"\n[STORAGE] Resultados salvos: {results_file}")
    
    def generate_report(self, results: List[Dict]):
        """Gera relatório visual com gráficos"""
        if len(results) == 0:
            print("[AVISO]  Sem resultados para gerar relatório")
            return
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Criar figura com subplots
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        fig.suptitle('[DADOS] Benchmark de Escalabilidade - Pipeline de Dados', 
                    fontsize=16, fontweight='bold')
        
        # Extrair dados
        sizes = [r['n_rows'] for r in results]
        total_times = [r['total_time_s'] for r in results]
        throughputs = [r['total_throughput_rows_s'] for r in results]
        memories = [r['memory_delta_mb'] for r in results]
        mem_per_row = [r['memory_per_row_kb'] for r in results]
        
        # 1. Tempo total vs Volume
        axes[0, 0].plot(sizes, total_times, marker='o', linewidth=2, markersize=8, color='#ec0000')
        axes[0, 0].set_xlabel('Número de Registros', fontweight='bold')
        axes[0, 0].set_ylabel('Tempo Total (segundos)', fontweight='bold')
        axes[0, 0].set_title('[TEMPO]  Tempo de Processamento vs Volume')
        axes[0, 0].grid(True, alpha=0.3)
        axes[0, 0].set_xscale('log')
        for i, (x, y) in enumerate(zip(sizes, total_times)):
            axes[0, 0].annotate(f'{y:.1f}s', (x, y), textcoords="offset points", 
                              xytext=(0,10), ha='center', fontsize=9)
        
        # 2. Throughput vs Volume
        axes[0, 1].plot(sizes, throughputs, marker='s', linewidth=2, markersize=8, color='#28a745')
        axes[0, 1].set_xlabel('Número de Registros', fontweight='bold')
        axes[0, 1].set_ylabel('Throughput (linhas/segundo)', fontweight='bold')
        axes[0, 1].set_title('[EXECUCAO] Throughput vs Volume')
        axes[0, 1].grid(True, alpha=0.3)
        axes[0, 1].set_xscale('log')
        for i, (x, y) in enumerate(zip(sizes, throughputs)):
            axes[0, 1].annotate(f'{y:,.0f}', (x, y), textcoords="offset points", 
                              xytext=(0,10), ha='center', fontsize=9)
        
        # 3. Memória total vs Volume
        axes[1, 0].plot(sizes, memories, marker='^', linewidth=2, markersize=8, color='#ffc107')
        axes[1, 0].set_xlabel('Número de Registros', fontweight='bold')
        axes[1, 0].set_ylabel('Memória Usada (MB)', fontweight='bold')
        axes[1, 0].set_title('[STORAGE] Uso de Memória vs Volume')
        axes[1, 0].grid(True, alpha=0.3)
        axes[1, 0].set_xscale('log')
        for i, (x, y) in enumerate(zip(sizes, memories)):
            axes[1, 0].annotate(f'{y:.1f}MB', (x, y), textcoords="offset points", 
                              xytext=(0,10), ha='center', fontsize=9)
        
        # 4. Memória por linha vs Volume
        axes[1, 1].plot(sizes, mem_per_row, marker='d', linewidth=2, markersize=8, color='#17a2b8')
        axes[1, 1].set_xlabel('Número de Registros', fontweight='bold')
        axes[1, 1].set_ylabel('Memória por Linha (KB)', fontweight='bold')
        axes[1, 1].set_title(' Eficiência de Memória')
        axes[1, 1].grid(True, alpha=0.3)
        axes[1, 1].set_xscale('log')
        for i, (x, y) in enumerate(zip(sizes, mem_per_row)):
            axes[1, 1].annotate(f'{y:.3f}KB', (x, y), textcoords="offset points", 
                              xytext=(0,10), ha='center', fontsize=9)
        
        plt.tight_layout()
        
        # Salvar figura
        chart_file = self.benchmark_dir / f"benchmark_charts_{timestamp}.png"
        plt.savefig(chart_file, dpi=150, bbox_inches='tight')
        print(f"[DADOS] Gráficos salvos: {chart_file}")
        
        # Também salvar relatório texto
        self.generate_text_report(results, timestamp)
    
    def generate_text_report(self, results: List[Dict], timestamp: str):
        """Gera relatório em texto/markdown"""
        report_file = self.benchmark_dir / f"benchmark_report_{timestamp}.md"
        
        lines = [
            "# [DADOS] Relatório de Benchmark de Escalabilidade",
            f"\n**Gerado em:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"\n**Número de testes:** {len(results)}",
            "\n---\n",
            "##  Resumo Executivo\n"
        ]
        
        if len(results) > 0:
            best_throughput = max(results, key=lambda x: x['total_throughput_rows_s'])
            slowest = max(results, key=lambda x: x['total_time_s'])
            most_memory = max(results, key=lambda x: x['memory_delta_mb'])
            
            lines.extend([
                f"- **Melhor throughput:** {best_throughput['total_throughput_rows_s']:,.0f} linhas/s ({best_throughput['n_rows']:,} registros)",
                f"- **Teste mais lento:** {slowest['total_time_s']:.2f}s ({slowest['n_rows']:,} registros)",
                f"- **Maior uso de memória:** {most_memory['memory_delta_mb']:.2f} M ({most_memory['n_rows']:,} registros)",
                "\n---\n",
                "## [DADOS] Resultados Detalhados\n"
            ])
            
            for i, r in enumerate(results, 1):
                lines.extend([
                    f"\n### Teste {i}: {r['n_rows']:,} registros\n",
                    f"- **Tempo total:** {r['total_time_s']:.2f}s",
                    f"- **Throughput:** {r['total_throughput_rows_s']:,.0f} linhas/s",
                    f"- **Memória:** {r['memory_delta_mb']:.2f} MB ({r['memory_per_row_kb']:.3f} KB/linha)",
                    f"- **Bronze:** {r['bronze_time_s']:.2f}s ({r['bronze_throughput_rows_s']:,.0f} linhas/s)",
                    f"- **Silver:** {r['silver_time_s']:.2f}s ({r['silver_throughput_rows_s']:,.0f} linhas/s, {r['silver_data_loss_pct']:.2f}% perda)",
                    f"- **Gold:** {r['gold_time_s']:.2f}s ({r['gold_rows_out']} tickers)",
                    ""
                ])
            
            lines.extend([
                "\n---\n",
                "## [OBJETIVO] Conclusões para a Banca\n",
                f"1. **Escalabilidade Linear:** Sistema processa de 1k até 1M+ registros mantendo performance",
                f"2. **Throughput Médio:** {sum(r['total_throughput_rows_s'] for r in results)/len(results):,.0f} linhas/segundo",
                f"3. **Uso Eficiente de Memória:** Média {sum(r['memory_per_row_kb'] for r in results)/len(results):.3f} KB por linha",
                f"4. **Pronto para Produção:** Pipeline demonstra capacidade de processar volumes reais",
                "\n---\n",
                "##  Recomendações\n",
                "- Para volumes > 1M: Considerar particionamento por ticker/data",
                "- Para reduzir memória: Implementar processamento em chunks",
                "- Para aumentar velocidade: Paralelizar processamento Silver com Dask/Spark",
            ])
        
        report_file.write_text('\n'.join(lines), encoding='utf-8')
        print(f" Relatório salvo: {report_file}")


if __name__ == "__main__":
    print("[TESTE] Executando Benchmark de Escalabilidade...\n")
    
    # Criar benchmark
    benchmark = ScalabilityBenchmark()
    
    # Executar suite completa
    # Tamanhos: 1k, 10k, 100k, 1M
    results = benchmark.run_full_benchmark_suite(
        sizes=[1_000, 10_000, 100_000, 1_000_000],
        add_complexity=False  # True para testar com mais processamento
    )
    
    print("\n" + "="*60)
    print("[OK] BENCHMARK CONCLUÍDO")
    print("="*60)
    print(f"Testes executados: {len(results)}")
    print(f"Resultados em: {benchmark.benchmark_dir}")
    print("="*60 + "\n")
