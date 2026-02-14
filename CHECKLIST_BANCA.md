# CHECKLIST PARA APRESENTACAO - BANCA SANTANDER

## Data: ___/___/2026
## Horario: ___:___

---

## Um dia antes da apresentacao

### Documentacao
- [ ] Atualizar README.md com seu nome
- [ ] Revisar SETUP_BANCA.md
- [ ] Preparar slides se for usar
- [ ] Garantir que o repositorio GitHub esta publico

### Ambiente Local
- [ ] Docker Desktop v24.0+ instalado
- [ ] Python 3.11+ instalado
- [ ] Git configurado
- [ ] Clonar repositorio em pasta limpa
- [ ] Testar pip install -r requirements.txt
- [ ] Testar docker compose up -d
- [ ] Verificar portas livres: 9092, 9000, 5432, 9090, 3000, 8080

### Testes Finais
- [ ] python test_e2e_completo.py deve passar 54/54 validacoes
- [ ] python processar_kafka_minio_refactored.py deve rodar sem erros
- [ ] MinIO deve estar acessivel: http://localhost:9001
- [ ] Grafana deve estar acessivel: http://localhost:3000
- [ ] Verificar que dados aparecem nos buckets Bronze/Silver/Gold

### Limpeza
- [ ] Remover arquivos temporarios
- [ ] Limpar logs antigos se estiverem muito grandes
- [ ] Conferir .gitignore
- [ ] Fazer commit final tipo "Preparacao para apresentacao"

---

## No dia da apresentacao (2 horas antes)

### Preparacao
- [ ] Carregar notebook 100%
- [ ] Testar projetor/compartilhamento de tela
- [ ] Verificar internet (usar cabo se possivel)
- [ ] Ter backup em pendrive com repositorio zipado

### Validacao Rapida (15 min)
```bash
# Limpar ambiente antigo
docker compose down -v

# Subir tudo de novo
docker compose up -d

# Aguardar 1 minuto

# Validar
python scripts/testing/validar_ambiente.py

# Rodar pipeline
python processar_kafka_minio_refactored.py

# Conferir resultado: 61k mensagens, 99.95% qualidade
```

### Abrir tabs do browser antes
- [ ] http://localhost:9001 (MinIO - ja logado)
- [ ] http://localhost:3000 (Grafana - ja logado)
- [ ] http://localhost:9090 (Prometheus)
- [ ] http://localhost:8080 (Airflow - ja logado)
- [ ] GitHub do projeto

### Terminais
- [ ] Terminal 1: Python ativado (.venv\Scripts\activate)
- [ ] Terminal 2: Pronto para docker logs se precisar
- [ ] Terminal 3: Backup por via das duvidas
- [ ] Fonte grande no terminal (legivel na projecao)

---

## Durante a apresentacao

### Roteiro de Demonstracao (5-7 minutos)

#### Minuto 1: Introducao
- [ ] Se apresentar
- [ ] Mostrar arquitetura (slide/diagrama)
- [ ] Explicar o tema (Mercado de Acoes B3)

#### Minuto 2: Validar Ambiente
```bash
docker ps  # Mostrar os 9 containers
python scripts/testing/validar_ambiente.py  # Tudo OK
```
- [ ] Explicar cada servico (Kafka, MinIO, PostgreSQL, etc)

#### Minuto 3-4: Executar Pipeline
```bash
python processar_kafka_minio_refactored.py
```
- [ ] Enquanto executa, ir explicando:
  - Extracao: Yahoo Finance API pra Kafka
  - Bronze: Dados crus em Parquet
  - Silver: Limpeza com 99.95% de qualidade
  - Gold: Agregacoes (volatilidade, etc)

#### Minuto 5: Mostrar Dados
- [ ] Abrir MinIO Console (http://localhost:9001)
- [ ] Navegar: santander-bronze > bronze > dt=YYYY-MM-DD
- [ ] Mostrar arquivo raw_data.parquet
- [ ] Fazer o mesmo para Silver e Gold

#### Minuto 6: Mostrar Observabilidade
- [ ] Abrir Grafana (http://localhost:3000)
- [ ] Mostrar dashboard "Data Quality"
- [ ] Explicar metricas: throughput, latencia, qualidade
- [ ] Comentar sobre os alertas configurados

#### Minuto 7: Testes E2E
```bash
python test_e2e_completo.py
```
- [ ] Mostrar resultado: 54/54 validacoes (100%)
- [ ] Explicar o que eh testado: Kafka, MinIO, PostgreSQL, Grafana, Airflow

#### Perguntas da Banca
- [ ] Estar preparado para explicar escolhas tecnicas
- [ ] Falar sobre escalabilidade
- [ ] Mencionar seguranca e LGPD
- [ ] Discutir melhorias futuras

---

## Respostas para perguntas comuns

### "Por que Kafka e nao outro sistema?"
Kafka foi escolhido por 3 motivos:
1. Streaming real-time com alta throughput (4k+ msgs/s comprovado nos testes)
2. Durabilidade com replicacao (nao perde dados)
3. Open source sem vendor lock-in, usado por LinkedIn, Netflix, Uber

### "Como garantir escalabilidade?"
A solucao escala em 4 niveis:
1. Kafka: aumentar particoes para paralelizacao
2. Consumers: multiplos consumers em consumer groups
3. Storage: MinIO suporta distribuicao multi-node
4. Computacao: Docker Compose pode evoluir pra Kubernetes com auto-scaling

### "Como lidar com LGPD?"
Implementei 3 camadas de protecao:
1. Auto-deteccao de PII (CPF, emails, telefones) no codigo
2. Mascaramento com SHA256 + salt antes da camada Silver
3. Buckets separados para dados mascarados vs. dados brutos
(ver arquivo src/masking_pipeline.py)

### "E se o pipeline falhar em producao?"
5 mecanismos de resiliencia:
1. Retry automatico com exponential backoff (utils.py)
2. Dead Letter Queue no Kafka pra mensagens problematicas
3. Alertas no Grafana disparam em caso de falha critica
4. Correlation IDs pra rastreamento de cada execucao
5. Airflow permite reprocessamento manual de qualquer data

### "Custos dessa solucao?"
Pra PoC: Zero custos (tudo open source local)
Pra producao AWS (estimativa 10k msgs/dia):
- Kafka/MSK: ~$90/mes
- S3 (MinIO > S3): ~$20/mes (100GB)
- RDS PostgreSQL: ~$50/mes (db.t3.small)
- Prometheus/Grafana: ~$30/mes
Total: ~$190/mes, escalavel conforme crescimento

---

## Plano B (se algo der errado)

### Problema: Docker nao sobe
Solucao:
```bash
# Reiniciar tudo
docker compose down -v
docker compose up -d --force-recreate
```
Tempo: 2-3 minutos

### Problema: Pipeline falha
Solucao:
1. Mostrar evidencias anteriores (screenshots)
2. Explicar arquitetura usando codigo-fonte
3. Mostrar testes passando: python test_e2e_completo.py

### Problema: Internet cai
Solucao:
1. Pipeline funciona offline (dados ja estao no Kafka)
2. Apenas extracao inicial precisa de internet
3. Demonstrar com dados locais no MinIO

### Problema: Banca nao consegue rodar
Solucao:
1. Ter video gravado da execucao (backup)
2. Oferecer acesso remoto seguro se precisar
3. Explicar passo a passo do SETUP_BANCA.md

---

## Depois da apresentacao

### Feedback
- [ ] Anotar perguntas que nao soube responder
- [ ] Registrar sugestoes da banca
- [ ] Agradecer pelo feedback

### Limpeza
- [ ] docker compose down (nao ocupar recursos)
- [ ] Fechar abas do browser
- [ ] Fazer backup final do codigo

---

## Notas importantes

Tempo de fala: Nao ultrapassar 10 minutos (deixar 5min pra perguntas)

Tom: Tecnico mas acessivel. Demonstrar dominio sem ser arrogante.

Postura: Confiante. Voce tem 100% de testes passando!

Foco: Mostrar funcionamento end-to-end e explicar decisoes arquiteturais

---

## Checklist final (5 minutos antes)

- [ ] Docker rodando (9 containers)
- [ ] MinIO logado com buckets visiveis
- [ ] Grafana logado com dashboards
- [ ] Terminal com fonte grande
- [ ] Browser com abas organizadas
- [ ] Slides/Diagrama prontos se for usar
- [ ] Agua/cafe
- [ ] Celular no silencioso

---

## Resumo

Voce implementou:
- Todos os requisitos do desafio
- 100% de testes passando (54/54)
- Pipeline end-to-end funcional
- Documentacao completa
- Escolhas tecnicas justificadas

Respire fundo, confie no trabalho e boa apresentacao!

---

Ultima revisao: ___/___/2026  
Responsavel: [SEU NOME]  
Status: [ ] PRONTO
