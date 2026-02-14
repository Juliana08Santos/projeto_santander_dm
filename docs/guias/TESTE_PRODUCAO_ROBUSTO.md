# GUIA DE TESTES ROBUSTOS DE PRODUCAO

## Visao Geral

O `test_producao_robusto.py` é uma suite de testes criada para validar o pipeline em cenarios reais de producao. Diferente dos testes basicos que verificam se os componentes estao funcionando, estes testes simulam situacoes problematicas que podem ocorrer em producao.

## Por que Estes Testes Sao Importantes

Em producao, sistemas lidam com:
- Falhas de rede intermitentes
- Dados corrompidos ou invalidos
- Picos de carga inesperados
- Tentativas de acesso nao autorizado
- Mensagens duplicadas
- Timeouts e latencia

Este teste garante que o sistema se comporta corretamente nestas situacoes.

## Categorias de Teste

### 1. ERRO & RECOVERY (3 testes)

**Objetivo:** Validar que o sistema detecta e recupera-se de falhas.

#### Teste 1.1: Kafka - Conexoes Invalidas
- Tenta conectar em servidor inexistente (porta 9999)
- Tenta conectar em IP nao roteavel (timeout)
- Valida que reconecta corretamente apos falha

**Resultados esperados:**
- Sistema rejeita conexao invalida
- Timeout respeitado (< 5 segundos)
- Reconexao bem-sucedida

#### Teste 1.2: MinIO - Falhas de Rede
- Tenta autenticar com credenciais erradas
- Tenta acessar bucket inexistente
- Tenta ler arquivo inexistente

**Resultados esperados:**
- Rejeita credenciais invalidas (403/401)
- Retorna NoSuchBucket
- Retorna NoSuchKey

#### Teste 1.3: PostgreSQL - Connection Pool
- Tenta conectar com senha errada
- Tenta conectar em database inexistente
- Abre 5 conexoes simultaneas

**Resultados esperados:**
- Rejeita credenciais invalidas
- Detecta database inexistente
- Suporta multiplas conexoes

---

### 2. DADOS CORROMPIDOS (3 testes)

**Objetivo:** Validar tratamento de dados invalidos ou malformados.

#### Teste 2.1: Validacao de Dados
- Envia JSON malformado ao Kafka
- Testa dados vazios (None, "", {}, [])
- Testa valores extremos (inf, -inf, NaN, numeros grandes)

**Resultados esperados:**
- Detecta JSON invalido
- Trata dados vazios corretamente
- Identifica infinitos e NaN

#### Teste 2.2: Tipos de Dados
- Valida ticker (string vs outros tipos)
- Valida price (numerico vs string)
- Valida volume (inteiro vs string)
- Valida timestamp (data vs invalido)

**Resultados esperados:**
- Detecta tipos incorretos
- Converte ou rejeita valores
- Identifica datas invalidas

#### Teste 2.3: Edge Cases
- DataFrame 100% nulo
- Registros duplicados exatos
- Outliers extremos (>3 desvios padrao)
- Strings vazias vs None
- Timestamps com timezone

**Resultados esperados:**
- Detecta DataFrame vazio
- Identifica duplicatas
- Encontra outliers
- Diferencia vazio de nulo
- Suporta timezones

---

### 3. CARGA & STRESS (3 testes)

**Objetivo:** Validar performance sob alta carga.

#### Teste 3.1: Kafka - Volume Alto
- Envia 1000 mensagens sequencialmente
- Usa compressao gzip e batching
- Mede throughput (msgs/segundo)

**Resultados esperados:**
- Envia todas as mensagens
- Throughput > 500 msgs/s
- Sem erros de timeout

#### Teste 3.2: MinIO - Escritas Concorrentes
- 10 threads escrevendo simultaneamente
- Cada thread escreve 1 arquivo
- Valida thread safety

**Resultados esperados:**
- Todas as escritas bem-sucedidas
- Nenhum conflito de concorrencia
- Dados integros

#### Teste 3.3: PostgreSQL - Performance
- Query simples (SELECT 1)
- Query agregada (COUNT)
- 10 queries sequenciais

**Resultados esperados:**
- Query simples < 1 segundo
- Query agregada < 2 segundos
- Media de tempo aceitavel

---

### 4. QUALIDADE DE DADOS (3 testes)

**Objetivo:** Validar regras de qualidade de dados.

#### Teste 4.1: Regras de Validacao
- Ticker formato correto (XXXX[3-4].SA)
- Preco positivo
- Volume positivo e nao-zero
- Timestamp parseavel
- Completude (% dados nao-nulos)
- Consistencia (price e volume juntos)

**Resultados esperados:**
- Detecta tickers invalidos
- Identifica precos negativos
- Encontra volumes invalidos
- Valida timestamps
- Calcula completude
- Identifica inconsistencias

#### Teste 4.2: Frescor dos Dados
- Identifica dados stale (> 1 hora)
- Calcula idade media
- Alerta se > 50% stale

**Resultados esperados:**
- Detecta dados antigos
- Mede latencia media
- Emite avisos apropriados

#### Teste 4.3: Validacao de Schema
- Valida tipos de colunas
- Detecta colunas extras
- Detecta colunas faltantes

**Resultados esperados:**
- Tipos corretos
- Nenhuma coluna extra
- Todas as colunas esperadas

---

### 5. SEGURANCA (2 testes)

**Objetivo:** Validar controles de seguranca.

#### Teste 5.1: Autenticacao
- MinIO sem credenciais
- PostgreSQL com senha errada
- Grafana sem autenticacao
- Arquivos SSL presentes
- Modulo security_advanced.py

**Resultados esperados:**
- Rejeita acesso sem credenciais
- Valida senhas
- Requer autenticacao em APIs
- Arquivos SSL configurados
- Features de seguranca implementadas

#### Teste 5.2: Mascaramento PII
- Mascaramento de CPF (parcial)
- Mascaramento de email (usuario)
- Mascaramento de nome (sobrenome)
- Mascaramento de telefone (digitos finais)

**Resultados esperados:**
- Dados sensiveis mascarados
- Dados originais nao vazam
- Tecnicas corretas aplicadas

---

### 6. IDEMPOTENCIA (2 testes)

**Objetivo:** Validar processamento idempotente.

#### Teste 6.1: Processamento Duplicado
- Processa mesma mensagem duas vezes
- Remove duplicatas de DataFrame
- Valida integridade apos deduplicacao

**Resultados esperados:**
- Detecta duplicatas
- Remove corretamente
- Integridade mantida

#### Teste 6.2: Exactly-Once Semantics
- Conta processamentos por mensagem
- Identifica duplicatas
- Processa cada mensagem unica uma vez
- Valida commit offset

**Resultados esperados:**
- Detecta mensagens duplicadas
- Processa exatamente uma vez
- Nenhuma mensagem perdida
- Offsets corretos

---

## Como Executar

### Execucao Basica
```bash
python test_producao_robusto.py
```

### Execucao com Script PowerShell
```powershell
.\scripts\testing\TESTE_PRODUCAO.ps1
```

### Pre-requisitos
- Docker containers rodando (kafka, postgres, minio)
- Python 3.9+
- Dependencias instaladas (requirements.txt)

## Interpretando Resultados

### Status de Teste Individual
- `[OK]`: Validacao passou
- `[ERRO]`: Validacao falhou
- `[AVISO]`: Comportamento esperado mas nao ideal

### Status Geral
- **APROVADO**: Taxa de sucesso >= 95%, zero falhas criticas
- **APROVADO COM RESSALVAS**: Taxa de sucesso >= 85%
- **NAO RECOMENDADO**: Taxa de sucesso >= 70%
- **REPROVADO**: Taxa de sucesso < 70%

### Exemplo de Saida
```
========================================
CATEGORIA 1: ERRO & RECOVERY
----------------------------------------

[PASSOU] ERRO & RECOVERY - Kafka - Conexoes Invalidas
  Tempo: 3.45s | Passou: 3 | Falhou: 0 | Avisos: 0
  [OK] Detecta servidor Kafka invalido corretamente
  [OK] Timeout respeitado (2.1s < 5s)
  [OK] Conecta corretamente apos testes de falha
```

## Boas Praticas

### Quando Executar
- Antes de cada deploy em producao
- Apos mudancas em componentes criticos
- Em testes de integracao continua (CI/CD)
- Periodicamente em ambiente de staging

### O Que Fazer Se Falhar
1. Identificar categoria com falha
2. Revisar logs detalhados do teste
3. Reproduzir falha manualmente
4. Corrigir codigo
5. Re-executar teste completo

### Adicionando Novos Testes
```python
def test_novo_cenario(self) -> TestResult:
    """Descricao do teste"""
    result = TestResult("CATEGORIA", "Nome do Teste")
    
    try:
        # Seu codigo de teste aqui
        result.add_pass("Validacao passou")
    except Exception as e:
        result.add_fail(f"Erro: {e}")
    
    result.finish()
    return result
```

## Metricas de Sucesso

### Targets de Producao
- **Disponibilidade**: 99.9% (3.65h downtime/ano)
- **Latencia P95**: < 100ms
- **Throughput**: > 1000 msgs/s
- **Recovery Time**: < 60s apos falha
- **Data Quality**: > 99% completude

### Validacoes Cobertas
- 17 testes robustos
- 6 categorias criticas
- ~100+ validacoes individuais
- Tempo de execucao: 2-3 minutos

## Limitacoes e Proximos Passos

### Limitacoes Atuais
- Nao testa failover entre replicas
- Nao simula falhas de hardware
- Nao testa disaster recovery completo
- Nao cobre todos os edge cases possiveis

### Melhorias Futuras
- Adicionar chaos engineering (simular crashes)
- Testes de carga distribuida
- Validacao de backups
- Testes de rollback
- Integracao com monitoring real-time

## Suporte

Para duvidas ou problemas:
1. Revise logs detalhados do teste
2. Verifique containers Docker: `docker ps`
3. Verifique logs dos servicos: `docker logs <container>`
4. Execute teste basico primeiro: `python test_e2e_completo.py`

## Referencias

- [test_e2e_completo.py](../test_e2e_completo.py) - Testes basicos
- [test_pipeline.py](../tests/test_pipeline.py) - Testes unitarios
- [CHECKLIST_BANCA.md](../CHECKLIST_BANCA.md) - Checklist completo
- [EXECUTAR_DEMONSTRACAO.md](../EXECUTAR_DEMONSTRACAO.md) - Guia de execucao
