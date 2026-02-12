# 📓 Células para Adicionar nos Notebooks

## Copie e cole estas células nos notebooks existentes para integrar Data Quality

---

## 🟫 01_bronze_extracao.ipynb

### Adicione ao FINAL do notebook (depois de salvar df_bronze):

```python
# ==========================================
# 📊 DATA QUALITY - BRONZE VALIDATION
# ==========================================

import sys
sys.path.insert(0, '../src')
from data_quality import DataQualityChecker

print("\n🔍 Executando validações de qualidade - BRONZE...")

# Configurar checker
checker = DataQualityChecker(
    project_root="..",
    quality_threshold=0.85,  # 85% mínimo para Bronze (dados crus)
    enable_alerts=True
)

# Executar validações
results = checker.run_quality_checks(
    df=df_bronze,  # Seu DataFrame Bronze
    layer='bronze',
    config={
        'critical_columns': ['ticker', 'timestamp', 'preco'],
        'timestamp_column': 'timestamp',
        'max_age_hours': 24,
        'range_rules': {
            'preco': {'min': 0, 'max': 100000, 'allow_null': False},
            'volume': {'min': 0, 'max': None, 'allow_null': True}
        }
    }
)

# Exibir resultado
print(f"\n{'='*60}")
print(f"📊 RESULTADO - BRONZE QUALITY CHECK")
print(f"{'='*60}")
print(f"✅ Score Geral: {results['overall_score']*100:.1f}%")
print(f"🎯 Status: {'✅ PASS' if results['passed'] else '❌ FAIL'}")
print(f"📊 Registros: {results['dataset_info']['rows']:,}")
print(f"📄 Relatório: {results['report_path']}")
print(f"{'='*60}\n")

# Exibir detalhes das validações
for metric, data in results['validations'].items():
    status = '✅' if data.get('passed', False) else '❌'
    score = data.get('score', data.get('passed', 0))
    print(f"{status} {metric.title():15s}: {score*100 if isinstance(score, float) else (100 if score else 0):.1f}%")
```

---

## 🥈 02_silver_limpeza.ipynb

### Adicione ao FINAL do notebook (depois de salvar df_silver):

```python
# ==========================================
# 📊 DATA QUALITY - SILVER VALIDATION
# ==========================================

import sys
sys.path.insert(0, '../src')
from data_quality import DataQualityChecker

print("\n🔍 Executando validações de qualidade - SILVER...")

# Configurar checker com threshold mais alto
checker = DataQualityChecker(
    project_root="..",
    quality_threshold=0.90,  # 90% para Silver (dados limpos)
    enable_alerts=True
)

# Executar validações
results = checker.run_quality_checks(
    df=df_silver,  # Seu DataFrame Silver
    layer='silver',
    config={
        'critical_columns': ['ticker', 'timestamp', 'preco', 'preco_anterior'],
        'unique_columns': [],  # Silver pode ter múltiplos ticks
        'timestamp_column': 'timestamp',
        'max_age_hours': 24,
        'range_rules': {
            'preco': {'min': 0, 'max': 100000, 'allow_null': False},
            'variacao_pct': {'min': -100, 'max': 100, 'allow_null': True}
        }
    }
)

# Exibir resultado
print(f"\n{'='*60}")
print(f"📊 RESULTADO - SILVER QUALITY CHECK")
print(f"{'='*60}")
print(f"✅ Score Geral: {results['overall_score']*100:.1f}%")
print(f"🎯 Status: {'✅ PASS' if results['passed'] else '❌ FAIL'}")
print(f"📊 Registros: {results['dataset_info']['rows']:,}")
print(f"📄 Relatório: {results['report_path']}")
print(f"{'='*60}\n")

# Exibir detalhes
for metric, data in results['validations'].items():
    status = '✅' if data.get('passed', False) else '❌'
    score = data.get('score', data.get('passed', 0))
    print(f"{status} {metric.title():15s}: {score*100 if isinstance(score, float) else (100 if score else 0):.1f}%")

# Quality Gate: Bloquear se falhou
if not results['passed']:
    print("\n⚠️  WARNING: Silver quality below threshold!")
    print("   Consider investigating data issues before promoting to Gold.")
```

---

## 🥇 03_gold_metricas.ipynb

### Adicione ao FINAL do notebook (depois de salvar df_gold):

```python
# ==========================================
# 📊 DATA QUALITY - GOLD VALIDATION
# ==========================================

import sys
sys.path.insert(0, '../src')
from data_quality import DataQualityChecker

print("\n🔍 Executando validações de qualidade - GOLD...")

# Configurar checker com threshold MÁXIMO
checker = DataQualityChecker(
    project_root="..",
    quality_threshold=0.95,  # 95% para Gold (dados críticos!)
    enable_alerts=True
)

# Executar validações completas
results = checker.run_quality_checks(
    df=df_gold,  # Seu DataFrame Gold
    layer='gold',
    config={
        'critical_columns': ['ticker', 'data', 'preco_medio', 'volume_total'],
        'unique_columns': ['ticker'],  # Um registro por ticker no agregado
        'timestamp_column': 'data',
        'max_age_hours': 48,
        'range_rules': {
            'preco_medio': {'min': 0, 'max': 100000, 'allow_null': False},
            'volume_total': {'min': 0, 'max': None, 'allow_null': False},
            'volatilidade': {'min': 0, 'max': 100, 'allow_null': True}
        },
        'expected_schema': {
            'ticker': 'object',
            'preco_medio': 'float',
            'volume_total': 'int'
        }
    }
)

# Exibir resultado
print(f"\n{'='*60}")
print(f"📊 RESULTADO - GOLD QUALITY CHECK")
print(f"{'='*60}")
print(f"✅ Score Geral: {results['overall_score']*100:.1f}%")
print(f"🎯 Status: {'✅ PASS' if results['passed'] else '❌ FAIL'}")
print(f"📊 Registros: {results['dataset_info']['rows']:,}")
print(f"📄 Relatório: {results['report_path']}")
print(f"{'='*60}\n")

# Exibir detalhes de todas validações
for metric, data in results['validations'].items():
    status = '✅' if data.get('passed', False) else '❌'
    score = data.get('score', data.get('passed', 0))
    print(f"{status} {metric.title():15s}: {score*100 if isinstance(score, float) else (100 if score else 0):.1f}%")

# Quality Gate CRÍTICO: Gold deve sempre passar
if not results['passed']:
    print("\n🚨 CRITICAL: Gold quality FAILED!")
    print(f"   Score: {results['overall_score']*100:.1f}% < {checker.quality_threshold*100:.1f}%")
    print("   ⛔ DO NOT PUBLISH TO PRODUCTION")
    print(f"   📋 Check report: {results['report_path']}")
    
    # Opcional: Lançar exceção para bloquear pipeline
    # raise ValueError("Gold quality gate failed!")
else:
    print("\n✅ Gold quality PASSED - Safe to publish!")
```

---

## 📊 04_analise_visualizacao.ipynb

### Adicione uma NOVA SEÇÃO no notebook para dashboard de qualidade:

```python
# ==========================================
# 📊 DATA QUALITY DASHBOARD
# ==========================================

import sys
sys.path.insert(0, '../src')
from quality_dashboard import QualityDashboard

print("\n📊 Gerando Dashboard de Data Quality...")

# Criar dashboard com histórico de 7 dias
dashboard = QualityDashboard(project_root="..")
dashboard_path = dashboard.generate_dashboard(days=7)

print(f"\n✅ Dashboard gerado com sucesso!")
print(f"📂 Arquivo: {dashboard_path}")
print(f"\n🌐 Abra no navegador: file:///{dashboard_path.absolute()}")

# Carregar histórico para análise
from data_quality import DataQualityChecker

checker = DataQualityChecker(project_root="..")

print("\n📈 HISTÓRICO DE QUALIDADE (últimos 7 dias):")
print("="*70)

for layer in ['bronze', 'silver', 'gold']:
    history = checker.get_quality_history(layer=layer, days=7)
    
    if len(history) > 0:
        avg_score = history['overall_score'].mean() * 100
        min_score = history['overall_score'].min() * 100
        max_score = history['overall_score'].max() * 100
        checks = len(history)
        
        print(f"\n{layer.upper():6s}:")
        print(f"  Checks: {checks}")
        print(f"  Score médio: {avg_score:.1f}%")
        print(f"  Score mín/máx: {min_score:.1f}% / {max_score:.1f}%")
    else:
        print(f"\n{layer.upper():6s}: Sem histórico")

print("\n" + "="*70)
```

### OU adicione uma visualização mais elaborada:

```python
# ==========================================
# 📊 VISUALIZAÇÃO AVANÇADA DE QUALIDADE
# ==========================================

import sys
sys.path.insert(0, '../src')
from data_quality import DataQualityChecker
import pandas as pd
import matplotlib.pyplot as plt

# Carregar histórico
checker = DataQualityChecker(project_root="..")

fig, axes = plt.subplots(3, 1, figsize=(12, 10))
fig.suptitle('📊 Histórico de Data Quality - Últimos 7 Dias', fontsize=16, fontweight='bold')

colors = {'bronze': '#CD7F32', 'silver': '#C0C0C0', 'gold': '#FFD700'}

for idx, layer in enumerate(['bronze', 'silver', 'gold']):
    history = checker.get_quality_history(layer=layer, days=7)
    
    if len(history) > 0:
        ax = axes[idx]
        ax.plot(history['timestamp'], history['overall_score'] * 100, 
               marker='o', linewidth=2, markersize=6, color=colors[layer])
        ax.axhline(y=90, color='red', linestyle='--', alpha=0.5, label='Threshold (90%)')
        ax.fill_between(history['timestamp'], history['overall_score'] * 100, 90, 
                        where=(history['overall_score'] * 100 >= 90), 
                        color='green', alpha=0.2, label='Above threshold')
        ax.fill_between(history['timestamp'], history['overall_score'] * 100, 90, 
                        where=(history['overall_score'] * 100 < 90), 
                        color='red', alpha=0.2, label='Below threshold')
        
        ax.set_title(f'{layer.upper()} Layer Quality', fontweight='bold')
        ax.set_ylabel('Quality Score (%)')
        ax.set_ylim(0, 105)
        ax.grid(True, alpha=0.3)
        ax.legend(loc='lower left')
        
        # Anotar último valor
        last_score = history['overall_score'].iloc[-1] * 100
        last_time = history['timestamp'].iloc[-1]
        ax.annotate(f'{last_score:.1f}%', 
                   xy=(last_time, last_score),
                   xytext=(10, 10), textcoords='offset points',
                   bbox=dict(boxstyle='round,pad=0.5', facecolor=colors[layer], alpha=0.7),
                   fontweight='bold', fontsize=10)

plt.xlabel('Timestamp')
plt.tight_layout()
plt.show()

print("✅ Gráficos de qualidade gerados!")
```

---

## 🚀 Como Adicionar

### Método 1: Manual
1. Abra cada notebook no Jupyter/VSCode
2. Copie a célula correspondente
3. Cole ao final do notebook
4. Execute para testar

### Método 2: Programático (avançado)

```python
# Script para adicionar células automaticamente
import nbformat as nbf

def add_quality_cell(notebook_path, cell_code):
    """Adiciona célula de quality check a um notebook"""
    nb = nbf.read(notebook_path, as_version=4)
    
    # Criar nova célula
    new_cell = nbf.v4.new_code_cell(cell_code)
    
    # Adicionar ao final
    nb.cells.append(new_cell)
    
    # Salvar
    nbf.write(nb, notebook_path)
    print(f"✅ Célula adicionada a {notebook_path}")

# Usar
bronze_cell = """# Código da célula Bronze aqui"""
add_quality_cell('01_bronze_extracao.ipynb', bronze_cell)
```

---

## ✅ Checklist de Integração

Após adicionar as células:

- [ ] Bronze notebook tem célula de quality check
- [ ] Silver notebook tem célula de quality check
- [ ] Gold notebook tem célula de quality check com gate crítico
- [ ] Análise notebook tem dashboard de qualidade
- [ ] Todos notebooks executam sem erros
- [ ] Relatórios HTML são gerados
- [ ] Histórico está sendo salvo em `data/quality/history/`
- [ ] Dashboard mostra tendências corretamente

---

## 🎯 Resultado Esperado

Ao executar os notebooks, você verá:

```
🔍 Executando validações de qualidade - BRONZE...

============================================
📊 PROGRESSO DATA QUALITY - 10:30:15
============================================
✅ Concluído: 6/6 etapas (100.0%)
⏱️  Tempo decorrido: 2.3 minutos
⏳ Tempo estimado restante: 0.0 minutos
🔄 Etapa atual: Gerando relatório HTML
[████████████████████████████████████████] 100.0%
============================================

✅ Validações concluídas!
📊 Score geral: 92.5%
🎯 Status: ✅ PASS
📄 Relatório: data/quality/reports/quality_report_bronze_20260209_103045.html

============================================================
📊 RESULTADO - BRONZE QUALITY CHECK
============================================================
✅ Score Geral: 92.5%
🎯 Status: ✅ PASS
📊 Registros: 1,250
📄 Relatório: data/quality/reports/quality_report_bronze_20260209_103045.html
============================================================

✅ Completeness   : 98.5%
✅ Uniqueness     : 100.0%
✅ Range          : 95.0%
✅ Freshness      : 100.0%
⚠️  Schema         : 75.0%
```

---

**Pronto! Agora seus notebooks têm Data Quality integrado nível Data Expert! 🚀**
