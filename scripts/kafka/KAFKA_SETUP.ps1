# Script para testar Kafka end-to-end rapidamente

Write-Host "`n=====================================" -ForegroundColor Cyan
Write-Host "  KAFKA STREAMING - SETUP RAPIDO" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan

# Passo 1: Instalar dependencias
Write-Host "`n[1/5] Instalando kafka-python..." -ForegroundColor Yellow
pip install kafka-python --quiet

# Passo 2: Iniciar Kafka com Docker
Write-Host "`n[2/5] Iniciando Kafka + Zookeeper (Docker)..." -ForegroundColor Yellow
docker-compose up -d

# Aguardar Kafka ficar pronto
Write-Host "`n[3/5] Aguardando Kafka inicializar (30s)..." -ForegroundColor Yellow
Start-Sleep -Seconds 30

# Passo 3: Verificar se Kafka esta rodando
Write-Host "`n[4/5] Verificando status..." -ForegroundColor Yellow
docker-compose ps

# Passo 4: Instrucoes
Write-Host "`n[5/5] Kafka pronto!" -ForegroundColor Green
Write-Host "`n=====================================" -ForegroundColor Cyan
Write-Host "  PROXIMOS PASSOS:" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host

"
1. Abrir TERMINAL 1 e rodar:
   python src/kafka_producer.py
   (Vai comecar a enviar dados de acoes)

2. Abrir TERMINAL 2 e rodar:
   python src/kafka_consumer.py
   (Vai processar os dados em tempo real)

3. Acessar Kafka UI:
   http://localhost:8080
   (Interface web para monitorar topicos/mensagens)

4. Ver dados processados:
   data/streaming/bronze/  (dados brutos)
   data/streaming/silver/  (dados limpos)
   data/streaming/gold/    (metricas agregadas)

5. Para parar:
   Ctrl+C nos terminais
   docker-compose down
"

Write-Host "`nKafka esta rodando em: localhost:9092" -ForegroundColor Green
Write-Host "Kafka UI em: http://localhost:8080" -ForegroundColor Green
Write-Host "`n===================================`n" -ForegroundColor Cyan
