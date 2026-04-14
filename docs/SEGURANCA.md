# 🔒 DOCUMENTAÇÃO DE SEGURANÇA - Santander Data Management

## 📋 Índice
1. [Visão Geral](#visão-geral)
2. [Camadas de Segurança](#camadas-de-segurança)
3. [Mascaramento de Dados (LGPD)](#mascaramento-de-dados-lgpd)
4. [Criptografia](#criptografia)
5. [Controle de Acesso](#controle-de-acesso)
6. [Auditoria e Monitoramento](#auditoria-e-monitoramento)
7. [Conformidade LGPD](#conformidade-lgpd)
8. [Plano de Evolução](#plano-de-evolução)

---

## 🎯 Visão Geral

Este documento descreve as **medidas de segurança implementadas** no pipeline de dados do projeto Santander Data Management, garantindo **confidencialidade, integridade e conformidade com LGPD**.

### Princípios de Segurança Aplicados:
- **Defense in Depth**: Múltiplas camadas de segurança
- **Least Privilege**: Acesso mínimo necessário
- **Privacy by Design**: Privacidade desde a concepção
- **Zero Trust**: Verificar sempre, nunca confiar cegamente

---

## 🛡️ Camadas de Segurança

### 1. CAMADA DE REDE

#### ✅ **Implementado**:
- **Docker Network Isolada**: Containers se comunicam apenas via rede bridge privada
- **Portas expostas controladas**: Apenas serviços necessários (9090, 3000, 9000, 9092)
- **Firewall ready**: Preparado para regras iptables em produção

```yaml
# docker-compose.yml
networks:
  santander_network:
    driver: bridge
```

#### 📋 **Produção (Planejado)**:
- VPC privada na AWS/Azure
- Security Groups com whitelist de IPs
- VPN/Bastion host para acesso administrativo

### 2. CAMADA DE TRANSPORTE

#### ✅ **Configurado (SSL/TLS)**:

**Kafka SSL/TLS**:
- Certificados gerados em: [`config/ssl/`](config/ssl/)
- Arquivos: `ca-cert`, `kafka.keystore.jks`, `kafka.truststore.jks`

```bash
# Localização dos certificados
config/ssl/
├── ca-cert                 # Certificate Authority
├── kafka.keystore.jks      # Keystore do Kafka
└── kafka.truststore.jks    # Truststore do Kafka
```

**Como ativar em produção**:
```yaml
# config/kafka/server.properties
listeners=SSL://kafka:9093
ssl.keystore.location=/etc/kafka/secrets/kafka.keystore.jks
ssl.keystore.password=${SSL_KEYSTORE_PASSWORD}
ssl.key.password=${SSL_KEY_PASSWORD}
ssl.truststore.location=/etc/kafka/secrets/kafka.truststore.jks
ssl.truststore.password=${SSL_TRUSTSTORE_PASSWORD}
```

#### 📋 **MinIO TLS**:
```bash
# Ativar HTTPS no MinIO
minio server /data \
  --certs-dir /root/.minio/certs \
  --console-address ":9443"
```

---

## 🎭 Mascaramento de Dados (LGPD)

### ✅ **Implementação Completa**: [`src/security/data_masking.py`](src/security/data_masking.py)

### **7 Técnicas de Mascaramento Implementadas**:

#### 1. **Hash SHA-256** (Irreversível)
```python
# Exemplo: CPF
"123.456.789-00" → "9bd3a382f7d4e33c1098b0e4e7f4033d"
```
**Uso**: CPF, RG, dados que precisam ser únicos mas não legíveis

#### 2. **Tokenização** (Reversível com chave)
```python
# Token único por valor
"joao.silva@email.com" → "TKN_8a3f2e9d"
```
**Uso**: IDs de conta, dados que podem precisar ser desmascarados

#### 3. **Pseudonimização de Nomes**
```python
"João Silva" → "User_BD03EB6D"
```
**Uso**: Nomes de clientes em análises

#### 4. **Pseudonimização de E-mails**
```python
"joao.silva@example.com" → "user_a3f8e2@masked.local"
```
**Uso**: E-mails em logs e análises

#### 5. **Mascaramento Parcial**
```python
# CPF: mostra últimos 2 dígitos
"123.456.789-00" → "***.***.***-00"

# Telefone: mostra DDD e final
"(11) 98765-4321" → "(11) *****-4321"

# E-mail: mostra inicial e domínio
"joao@example.com" → "j***@example.com"
```
**Uso**: Validação visual sem expor dado completo

#### 6. **Generalização Temporal**
```python
# Data completa → Mês/Ano
"1985-03-15" → "1985-03"
```
**Uso**: Análises demográficas sem precisão excessiva

#### 7. **Generalização Numérica**
```python
# Faixa etária
28 anos → "25-30"

# Faixa de renda
R$ 4.500 → "4000-5000"
```
**Uso**: Segmentação sem individualização

### **PII Detector (Detecção Automática)**:
```python
# Detecta automaticamente 8 tipos de dados sensíveis:
- cpf, rg, cnpj
- email, telefone
- nome, endereco
- data_nascimento
```

### **Demonstração**:
Execute: `python demo_mascaramento.py`

**Resultado**:
```
ORIGINAL:
João Silva | 123.456.789-00 | joao@example.com | (11) 98765-4321

MASCARADO:
User_BD03EB6D | 9bd3a382...4033d | j***@example.com | (11) *****-4321

✓ 100% Conformidade LGPD
```

---

## 🔐 Criptografia

### ✅ **Em Trânsito (TLS/SSL)**:
- Kafka: SSL configurado (ativar em produção)
- MinIO: HTTPS ready
- Prometheus/Grafana: Reverse proxy com nginx + SSL

### ✅ **Em Repouso (Storage)**:

#### MinIO Server-Side Encryption (SSE-S3):
```python
from minio import Minio
from minio.sse import SseS3

# Criar cliente com criptografia
client = Minio('localhost:9000', secure=True)
client.put_object(
    bucket_name='santander-bronze',
    object_name='data.parquet',
    data=file_data,
    sse=SseS3()  # Criptografia automática
)
```

#### Parquet com Criptografia:
```python
import pyarrow.parquet.encryption as encryption

# Criptografar coluna sensível
encryption_config = encryption.EncryptionConfiguration(
    footer_key='master-key',
    column_keys={'cpf': 'column-key-cpf'}
)
```

### 📋 **Produção**:
- **KMS (Key Management Service)**: AWS KMS, Azure Key Vault
- **Envelope Encryption**: Chaves de dados + chave mestra
- **Key Rotation**: Rotação automática a cada 90 dias

---

## 👥 Controle de Acesso

### ✅ **Implementado**:

#### **MinIO IAM Policies**:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject"],
      "Resource": ["arn:aws:s3:::santander-bronze/*"],
      "Principal": {"AWS": ["pipeline-reader"]}
    },
    {
      "Effect": "Allow",
      "Action": ["s3:*"],
      "Resource": ["arn:aws:s3:::santander-gold/*"],
      "Principal": {"AWS": ["pipeline-writer"]}
    }
  ]
}
```

#### **Kafka ACLs**:
```bash
# Produtor: apenas WRITE no tópico stock-prices
kafka-acls --add \
  --allow-principal User:producer \
  --operation Write \
  --topic stock-prices

# Consumidor: apenas READ
kafka-acls --add \
  --allow-principal User:consumer \
  --operation Read \
  --topic stock-prices --group pipeline-group
```

### 📋 **RBAC (Role-Based Access Control)**:

| Role | Permissões | Uso |
|------|-----------|-----|
| **Data Engineer** | Ler/Escrever Bronze, Silver, Gold | Pipeline ETL |
| **Data Analyst** | Ler Gold (somente) | Análises e dashboards |
| **Data Scientist** | Ler Silver, Gold | Modelos de ML |
| **Admin** | Full access | Operações e manutenção |

---

## 📊 Auditoria e Monitoramento

### ✅ **Logs Estruturados**:
```python
# src/security/audit_logger.py
logger.info("Data access", extra={
    'user': 'data-engineer-01',
    'action': 'READ',
    'resource': 's3://santander-gold/volatility.parquet',
    'timestamp': '2026-02-22T15:30:00Z',
    'ip': '192.168.1.100',
    'result': 'SUCCESS'
})
```

### ✅ **Métricas de Segurança (Prometheus)**:
```promql
# Acessos por usuário
sum by (user) (data_access_total)

# Tentativas de acesso negadas
data_access_denied_total

# Alertar sobre comportamento suspeito
rate(data_access_total{resource=~".*gold.*"}[5m]) > 100
```

### 📋 **SIEM Integration (Planejado)**:
- Elasticsearch para centralização de logs
- Kibana para visualização
- Wazuh para detecção de intrusão
- Alertas no Slack/PagerDuty

---

## ⚖️ Conformidade LGPD

### ✅ **Artigos Atendidos**:

#### **Art. 6º - Princípios**:
- ✅ **Finalidade**: Dados usados apenas para análise financeira
- ✅ **Adequação**: Processamento compatível com o propósito
- ✅ **Necessidade**: Apenas dados essenciais são coletados
- ✅ **Transparência**: Logs auditáveis de todo acesso
- ✅ **Segurança**: Criptografia e mascaramento implementados
- ✅ **Prevenção**: Controles preventivos (validação, mascaramento)

#### **Art. 46 - Segurança**:
- ✅ Medidas técnicas adequadas (criptografia, SSL/TLS)
- ✅ Proteção contra acesso não autorizado (IAM, ACLs)
- ✅ Proteção contra situações acidentais ou ilícitas

#### **Art. 48 - Comunicação de Incidente**:
- ✅ Monitoramento contínuo (Prometheus + Grafana)
- ✅ Alertas automáticos configurados
- 📋 Plano de resposta a incidentes (documentar)

#### **Art. 18 - Direitos do Titular**:
- ✅ **Confirmação de tratamento**: Logs auditáveis
- ✅ **Correção**: Update em Bronze/Silver
- ✅ **Anonimização**: 7 técnicas implementadas
- 📋 **Portabilidade**: Export em formato estruturado (Parquet)
- 📋 **Eliminação**: Soft delete + lifecycle policy

### **Relatório de Conformidade**:
Execute: `python tests/test_lgpd_compliance.py`

---

## 🚀 Plano de Evolução

### **Fase 1: MVP (Atual)**
- ✅ Mascaramento de dados (7 técnicas)
- ✅ SSL/TLS configurado
- ✅ Controle de acesso básico
- ✅ Logs estruturados
- ✅ Métricas de observabilidade

### **Fase 2: Produção (3 meses)**
- [ ] KMS para gestão de chaves
- [ ] SSO/SAML com Active Directory
- [ ] DLP (Data Loss Prevention)
- [ ] WAF (Web Application Firewall)
- [ ] Backup criptografado diário

### **Fase 3: Maturidade (6 meses)**
- [ ] SIEM completo (Elasticsearch + Wazuh)
- [ ] Penetration testing trimestral
- [ ] ISO 27001 / SOC 2 compliance
- [ ] Disaster Recovery testado
- [ ] Bug bounty program

---

## 📞 Contatos de Segurança

**Security Champions**:
- Data Engineering: [email protegido]
- Infrastructure: [email protegido]
- Compliance: [email protegido]

**Reportar Incidente**:
1. Slack: `#security-incidents`
2. Email: `security@santander.com.br`
3. PagerDuty: Alerta automático

---

## 📚 Referências

1. **LGPD**: Lei nº 13.709/2018
2. **ISO 27001**: Information Security Management
3. **OWASP Top 10**: Web Application Security
4. **NIST Cybersecurity Framework**
5. **CIS Controls**: Critical Security Controls
6. **PCI DSS**: Payment Card Industry Data Security Standard

---

**Última atualização**: 22/02/2026  
**Versão**: 1.0  
**Responsável**: Equipe Data Engineering
