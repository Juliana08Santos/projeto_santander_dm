# Script para instalar Docker Desktop no Windows

Write-Host "`n╔════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║     INSTALACAO AUTOMATICA DO DOCKER DESKTOP           ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════╝`n" -ForegroundColor Cyan

# Verificar se esta rodando como administrador
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

if (-not $isAdmin) {
    Write-Host "[AVISO]  ATENCAO: Este script precisa ser executado como ADMINISTRADOR" -ForegroundColor Yellow
    Write-Host "`nComo executar como administrador:" -ForegroundColor Cyan
    Write-Host "1. Fechar este terminal" -ForegroundColor White
    Write-Host "2. Clicar com botao direito no PowerShell" -ForegroundColor White
    Write-Host "3. Selecionar 'Executar como Administrador'" -ForegroundColor White
    Write-Host "4. Navegar ate: cd $PWD" -ForegroundColor White
    Write-Host "5. Rodar: .\INSTALAR_DOCKER.ps1`n" -ForegroundColor White
    
    Write-Host "OU usar o metodo manual (mais simples):" -ForegroundColor Green
    Write-Host "1. Baixar: https://desktop.docker.com/win/main/amd64/Docker%20Desktop%20Installer.exe" -ForegroundColor White
    Write-Host "2. Executar o arquivo baixado (vai pedir senha de admin automaticamente)`n" -ForegroundColor White
    exit 1
}

Write-Host "[OK] Executando como Administrador`n" -ForegroundColor Green

# URL do instalador Docker Desktop
$dockerUrl = "https://desktop.docker.com/win/main/amd64/Docker%20Desktop%20Installer.exe"
$installerPath = "$env:TEMP\DockerDesktopInstaller.exe"

Write-Host "[1/4] Baixando Docker Desktop..." -ForegroundColor Yellow
Write-Host "      Tamanho: ~500 MB" -ForegroundColor Gray
Write-Host "      Origem: $dockerUrl`n" -ForegroundColor Gray

try {
    # Download com barra de progresso
    $ProgressPreference = 'SilentlyContinue'
    Invoke-WebRequest -Uri $dockerUrl -OutFile $installerPath -UseBasicParsing
    Write-Host "      [OK] Download concluido!`n" -ForegroundColor Green
    
    Write-Host "[2/4] Iniciando instalacao..." -ForegroundColor Yellow
    Write-Host "      Isso pode levar 5-10 minutos`n" -ForegroundColor Gray
    
    # Instalar Docker Desktop silenciosamente
    Start-Process -FilePath $installerPath -ArgumentList "install", "--quiet", "--accept-license" -Wait -NoNewWindow
    
    Write-Host "[3/4] Limpando arquivos temporarios..." -ForegroundColor Yellow
    Remove-Item -Path $installerPath -Force -ErrorAction SilentlyContinue
    Write-Host "      [OK] Arquivos removidos`n" -ForegroundColor Green
    
    Write-Host "[4/4] Instalacao concluida!" -ForegroundColor Green
    Write-Host "`n╔════════════════════════════════════════════════════════╗" -ForegroundColor Green
    Write-Host "║          DOCKER DESKTOP INSTALADO COM SUCESSO!        ║" -ForegroundColor Green
    Write-Host "╚════════════════════════════════════════════════════════╝`n" -ForegroundColor Green
    
    Write-Host "[AVISO]  PROXIMOS PASSOS IMPORTANTES:`n" -ForegroundColor Yellow
    
    Write-Host "1. REINICIAR O WINDOWS (obrigatorio)" -ForegroundColor Red
    Write-Host "   O Docker precisa de componentes do sistema inicializados" -ForegroundColor Gray
    Write-Host "   Comando: Restart-Computer`n" -ForegroundColor White
    
    Write-Host "2. APOS REINICIAR:" -ForegroundColor Cyan
    Write-Host "   - Abrir Docker Desktop (icone na Area de Trabalho)" -ForegroundColor White
    Write-Host "   - Aguardar 'Docker is running' aparecer (~2 min)" -ForegroundColor White
    Write-Host "   - Voltar neste projeto`n" -ForegroundColor White
    
    Write-Host "3. TESTAR KAFKA:" -ForegroundColor Green
    Write-Host "   .\KAFKA_SETUP.ps1" -ForegroundColor White
    Write-Host "   .\KAFKA_TEST.ps1`n" -ForegroundColor White
    
    Write-Host "Deseja reiniciar o Windows agora? (digite 'sim')" -ForegroundColor Yellow
    $resposta = Read-Host
    
    if ($resposta -eq 'sim') {
        Write-Host "`n Reiniciando em 10 segundos..." -ForegroundColor Cyan
        Write-Host "   (Pressione Ctrl+C para cancelar)`n" -ForegroundColor Gray
        Start-Sleep -Seconds 10
        Restart-Computer -Force
    } else {
        Write-Host "`n[OK] OK. Lembre-se de reiniciar antes de usar o Docker!`n" -ForegroundColor Yellow
    }
    
} catch {
    Write-Host "`n[ERRO] ERRO durante a instalacao:" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    Write-Host "`nTENTE O METODO MANUAL:" -ForegroundColor Yellow
    Write-Host "1. Abrir: https://desktop.docker.com/win/main/amd64/Docker%20Desktop%20Installer.exe" -ForegroundColor White
    Write-Host "2. Baixar e executar o instalador" -ForegroundColor White
    Write-Host "3. Seguir o assistente de instalacao`n" -ForegroundColor White
    exit 1
}
