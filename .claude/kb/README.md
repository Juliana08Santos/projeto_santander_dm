# Knowledge Base - Santander Data Engineering Project

Esta pasta contém conhecimento especializado organizado por domínio para auxiliar no desenvolvimento e finalização do projeto.

## Estrutura

```text
.claude/kb/
├── data-engineering.md         # Best practices de Data Engineering
├── kafka-streaming.md           # Padrões de streaming com Kafka
├── quality-metrics.md           # Frameworks de qualidade de dados
├── lambda-architecture.md       # Arquitetura Lambda
├── medallion-architecture.md    # Bronze/Silver/Gold patterns
├── observability.md             # Prometheus, Grafana, tracing
├── lgpd-compliance.md           # Conformidade LGPD
├── python-best-practices.md     # Padrões Python para DE
├── testing-strategies.md        # Estratégias de teste para pipelines
└── performance-tuning.md        # Otimização de performance
```

## Como Usar

Cada arquivo de knowledge base contém:
1. **Conceitos fundamentais** - Teoria e princípios
2. **Best Practices** - Padrões e recomendações
3. **Anti-patterns** - O que evitar
4. **Exemplos práticos** - Código e implementações
5. **Checklists** - Validação de conformidade

## Domínios Principais

### 1. Data Engineering
- Padrões de ingestão de dados
- ETL vs ELT
- Data pipeline orchestration
- Error handling e retry strategies

### 2. Quality & Testing
- Dimensões de qualidade (6 pilares)
- Testing pyramid para data
- Property-based testing
- Data validation frameworks

### 3. Architecture
- Lambda architecture
- Medallion architecture
- Microservices for data
- Event-driven patterns

### 4. Observability
- Métricas (RED, USE, Four Golden Signals)
- Logging estruturado
- Distributed tracing
- Alerting strategies

### 5. Security & Compliance
- LGPD/GDPR best practices
- Data masking techniques
- Encryption strategies
- Audit logging

## Uso em Prompts

Referencie a knowledge base em seus prompts:
```
"Seguindo as best practices de .claude/kb/data-engineering.md, 
implemente um robust extractor com retry e circuit breaker..."
```

---

*Knowledge base atualizada em Abril 2026*
