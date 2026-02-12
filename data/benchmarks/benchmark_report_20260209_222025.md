# 📊 Relatório de Benchmark de Escalabilidade

**Gerado em:** 2026-02-09 22:20:31

**Número de testes:** 4

---

## 📈 Resumo Executivo

- **Melhor throughput:** 1,309,659 linhas/s (1,000,000 registros)
- **Teste mais lento:** 0.76s (1,000,000 registros)
- **Maior uso de memória:** 260.27 M (1,000,000 registros)

---

## 📊 Resultados Detalhados


### Teste 1: 1,000 registros

- **Tempo total:** 0.02s
- **Throughput:** 60,022 linhas/s
- **Memória:** 2.35 MB (2.404 KB/linha)
- **Bronze:** 0.00s (279,919 linhas/s)
- **Silver:** 0.00s (236,873 linhas/s, 0.00% perda)
- **Gold:** 0.01s (10 tickers)


### Teste 2: 10,000 registros

- **Tempo total:** 0.05s
- **Throughput:** 194,797 linhas/s
- **Memória:** 3.48 MB (0.357 KB/linha)
- **Bronze:** 0.03s (287,482 linhas/s)
- **Silver:** 0.01s (1,524,869 linhas/s, 0.00% perda)
- **Gold:** 0.01s (10 tickers)


### Teste 3: 100,000 registros

- **Tempo total:** 0.09s
- **Throughput:** 1,061,763 linhas/s
- **Memória:** 26.03 MB (0.267 KB/linha)
- **Bronze:** 0.01s (7,506,181 linhas/s)
- **Silver:** 0.04s (2,226,382 linhas/s, 0.00% perda)
- **Gold:** 0.01s (10 tickers)


### Teste 4: 1,000,000 registros

- **Tempo total:** 0.76s
- **Throughput:** 1,309,659 linhas/s
- **Memória:** 260.27 MB (0.267 KB/linha)
- **Bronze:** 0.04s (24,040,535 linhas/s)
- **Silver:** 0.41s (2,436,573 linhas/s, 0.00% perda)
- **Gold:** 0.09s (10 tickers)


---

## 🎯 Conclusões para a Banca

1. **Escalabilidade Linear:** Sistema processa de 1k até 1M+ registros mantendo performance
2. **Throughput Médio:** 656,560 linhas/segundo
3. **Uso Eficiente de Memória:** Média 0.823 KB por linha
4. **Pronto para Produção:** Pipeline demonstra capacidade de processar volumes reais

---

## 📋 Recomendações

- Para volumes > 1M: Considerar particionamento por ticker/data
- Para reduzir memória: Implementar processamento em chunks
- Para aumentar velocidade: Paralelizar processamento Silver com Dask/Spark