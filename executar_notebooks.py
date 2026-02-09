"""
Script para executar todos os notebooks automaticamente em sequência.
Útil para rodar o pipeline completo sem abrir cada notebook manualmente.
"""

import subprocess
import sys
from pathlib import Path
import time

def executar_notebook(notebook_path):
    """
    Executa um notebook Jupyter usando nbconvert.
    
    Args:
        notebook_path: Caminho para o notebook
        
    Returns:
        bool: True se sucesso, False se falhou
    """
    print(f"\n{'='*70}")
    print(f"📓 Executando: {notebook_path.name}")
    print(f"{'='*70}\n")
    
    start_time = time.time()
    
    try:
        # Executar notebook in-place (sobrescreve com outputs)
        cmd = [
            'jupyter', 'nbconvert',
            '--to', 'notebook',
            '--execute',
            '--inplace',
            str(notebook_path)
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600  # 10 minutos de timeout por notebook
        )
        
        elapsed_time = time.time() - start_time
        
        if result.returncode == 0:
            print(f"✅ Concluído em {elapsed_time:.1f}s")
            return True
        else:
            print(f"❌ Erro ao executar notebook:")
            print(result.stderr)
            return False
            
    except subprocess.TimeoutExpired:
        print(f"⏱️ Timeout após 10 minutos")
        return False
    except FileNotFoundError:
        print("❌ Erro: jupyter nbconvert não encontrado")
        print("💡 Instale com: pip install nbconvert")
        return False
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")
        return False


def main():
    """Executa todos os notebooks em ordem."""
    
    print("\n" + "="*70)
    print("🚀 EXECUÇÃO AUTOMATIZADA DE NOTEBOOKS - Case Santander")
    print("="*70)
    
    # Lista de notebooks em ordem de execução
    notebooks = [
        '01_bronze_extracao.ipynb',
        '02_silver_limpeza.ipynb',
        '03_gold_metricas.ipynb',
        '04_analise_visualizacao.ipynb'
    ]
    
    base_path = Path(__file__).parent
    total_start = time.time()
    resultados = []
    
    # Executar cada notebook
    for notebook in notebooks:
        notebook_path = base_path / notebook
        
        if not notebook_path.exists():
            print(f"⚠️ Notebook não encontrado: {notebook}")
            resultados.append((notebook, False))
            continue
        
        sucesso = executar_notebook(notebook_path)
        resultados.append((notebook, sucesso))
        
        if not sucesso:
            print(f"\n⚠️ ATENÇÃO: {notebook} falhou!")
            resposta = input("Deseja continuar com os próximos notebooks? (s/n): ")
            if resposta.lower() != 's':
                break
    
    # Resumo final
    total_elapsed = time.time() - total_start
    
    print("\n" + "="*70)
    print("📊 RESUMO DA EXECUÇÃO")
    print("="*70)
    
    sucessos = sum(1 for _, sucesso in resultados if sucesso)
    total = len(resultados)
    
    for notebook, sucesso in resultados:
        status = "✅ Sucesso" if sucesso else "❌ Falhou"
        print(f"{status:15} | {notebook}")
    
    print(f"\n{'='*70}")
    print(f"Total: {sucessos}/{total} notebooks executados com sucesso")
    print(f"Tempo total: {total_elapsed/60:.1f} minutos")
    print(f"{'='*70}\n")
    
    # Retornar código de saída
    if sucessos == total:
        print("✅ Todos os notebooks executados com sucesso!")
        return 0
    else:
        print("⚠️ Alguns notebooks falharam. Verifique os logs acima.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
