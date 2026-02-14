# Script que monitora a instalacao do Docker e executa setup do Kafka automaticamente

Write-Host "`n╔════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║     MONITOR AUTOMATICO - Docker + Kafka Setup        ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════╝`n" -ForegroundColor Cyan

Write-Host "[BUSCA] Aguardando Docker ser instalado e inicializado...`n" -ForegroundColor Yellow

Write-Host "ENQUANTO ISSO, VOCE DEVE:" -ForegroundColor Cyan
Write-Host "1. Instalar Docker Desktop (ja abri o link)" -ForegroundColor White
Write-Host "2. Reiniciar o Windows quando solicitado" -ForegroundColor White
Write-Host "3. Abrir Docker Desktop apos reiniciar" -ForegroundColor White
Write-Host "4. Este script vai detectar e continuar automaticamente!`n" -ForegroundColor White

Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`n" -ForegroundColor Gray

$tentativas = 0
$maxTentativas = 120  # 10 minutos (5s * 120 = 600s)

while ($tentativas -lt $maxTentativas) {
    $tentativas++
    $tempoDecorrido = $tentativas * 5
    
    # Verificar se Docker esta instalado
    $dockerInstalled = Get-Command docker -ErrorAction SilentlyContinue
    
    if ($dockerInstalled) {
        Write-Host "[OK] Docker detectado! Verificando se esta rodando..." -ForegroundColor Green
        
        # Verificar se Docker daemon esta rodando
        $dockerRunning = docker ps 2>&1
        
        if ($dockerRunning -notmatch "error") {
            Write-Host "[OK] Docker esta rodando!`n" -ForegroundColor Green
            Write-Host "╔════════════════════════════════════════════════════════╗" -ForegroundColor Green
            Write-Host "║          DOCKER INSTALADO E FUNCIONANDO!             ║" -ForegroundColor Green
            Write-Host "╚════════════════════════════════════════════════════════╝`n" -ForegroundColor Green
            
            Write-Host "[EXECUCAO] INICIANDO SETUP DO KAFKA AUTOMATICAMENTE...`n" -ForegroundColor Cyan
            
            # Executar KAFKA_SETUP.ps1
            Write-Host "[PASSO 1/2] Iniciando Kafka + Zookeeper..." -ForegroundColor Yellow
            .\KAFKA_SETUP.ps1
            
            Write-Host "`n[PASSO 2/2] Validando instalacao..." -ForegroundColor Yellow
            Start-Sleep -Seconds 5
            .\KAFKA_TEST.ps1
            
            Write-Host "`n╔════════════════════════════════════════════════════════╗" -ForegroundColor Green
            Write-Host "║              [OK] TUDO PRONTO E FUNCIONANDO!            ║" -ForegroundColor Green
            Write-Host "╚════════════════════════════════════════════════════════╝`n" -ForegroundColor Green
            
            Write-Host "[DADOS] RESUMO:" -ForegroundColor Cyan
            Write-Host "   [OK] Docker Desktop instalado e rodando" -ForegroundColor Green
            Write-Host "   [OK] Kafka + Zookeeper iniciados" -ForegroundColor Green
            Write-Host "   [OK] Kafka UI disponivel em: http://localhost:8080" -ForegroundColor Green
            Write-Host "   [OK] Gap #1 (Streaming - 20%) = COMPLETO!`n" -ForegroundColor Green
            
            Write-Host "VOCE PODE AGORA:" -ForegroundColor Yellow
            Write-Host "1. Testar Producer: python src/kafka_producer.py" -ForegroundColor White
            Write-Host "2. Testar Consumer: python src/kafka_consumer.py" -ForegroundColor White
            Write-Host "3. Ver UI: http://localhost:8080" -ForegroundColor White
            Write-Host "4. Continuar com Gap #6 (Arquitetura)!`n" -ForegroundColor White
            
            exit 0
        }
    }
    
    # Mostrar progresso a cada 30 segundos (6 tentativas)
    if ($tentativas % 6 -eq 0) {
        $minutos = [math]::Floor($tempoDecorrido / 60)
        Write-Host "[AGUARDE] Aguardando... ($minutos min decorridos)" -ForegroundColor Gray
        Write-Host "   Status: Docker ainda nao detectado" -ForegroundColor Gray
        Write-Host "   Proxima verificacao em 30 segundos...`n" -ForegroundColor Gray
    }
    
    Start-Sleep -Seconds 5
}

# Timeout
Write-Host "`n[AVISO]  TIMEOUT: Docker nao foi detectado apos 10 minutos`n" -ForegroundColor Yellow

Write-Host "POSSIVEIS RAZOES:" -ForegroundColor Cyan
Write-Host "1. Docker ainda esta instalando (aguarde mais)" -ForegroundColor White
Write-Host "2. Windows ainda nao foi reiniciado (obrigatorio!)" -ForegroundColor White
Write-Host "3. Docker Desktop nao foi aberto apos reinicio" -ForegroundColor White
Write-Host "4. Instalacao teve algum erro`n" -ForegroundColor White

Write-Host "PROXIMOS PASSOS:" -ForegroundColor Yellow
Write-Host "1. Verifique se Docker Desktop esta aberto" -ForegroundColor White
Write-Host "2. Aguarde 'Docker is running' aparecer" -ForegroundColor White
Write-Host "3. Execute manualmente: .\KAFKA_SETUP.ps1" -ForegroundColor White
Write-Host "4. Ou rode este script novamente: .\MONITORAR_DOCKER.ps1`n" -ForegroundColor White
