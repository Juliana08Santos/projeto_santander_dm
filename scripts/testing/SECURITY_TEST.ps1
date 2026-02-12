# Security Advanced Test Script
# Testa todos os componentes do sistema de segurança avançada

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  SECURITY ADVANCED - TESTE COMPLETO" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$ErrorCount = 0
$TotalTests = 7

# Função para exibir resultado
function Show-Result {
    param($TestName, $Success, $Message)
    if ($Success) {
        Write-Host "[OK]" -ForegroundColor Green -NoNewline
        Write-Host " $TestName" -ForegroundColor White
        Write-Host "    $Message" -ForegroundColor Gray
    } else {
        Write-Host "[FAIL]" -ForegroundColor Red -NoNewline
        Write-Host " $TestName" -ForegroundColor White
        Write-Host "    $Message" -ForegroundColor Yellow
        $script:ErrorCount++
    }
    Write-Host ""
}

# Teste 1: Verificar módulo existe
Write-Host "Teste 1/$TotalTests : Verificar modulo security_advanced.py..." -ForegroundColor Cyan
if (Test-Path "src/security_advanced.py") {
    Show-Result "Arquivo Existe" $true "src/security_advanced.py encontrado"
} else {
    Show-Result "Arquivo Existe" $false "src/security_advanced.py nao encontrado"
}

# Teste 2: Importar módulo
Write-Host "Teste 2/$TotalTests : Importar modulo security_advanced..." -ForegroundColor Cyan
try {
    $importResult = python -c "from src.security_advanced import SecurityManager; print('OK')" 2>&1
    if ($LASTEXITCODE -eq 0) {
        Show-Result "Import Module" $true "Modulo importado com sucesso"
    } else {
        Show-Result "Import Module" $false "Erro ao importar: $importResult"
    }
} catch {
    Show-Result "Import Module" $false "Erro ao importar modulo"
}

# Teste 3: PII Detection
Write-Host "Teste 3/$TotalTests : Testar deteccao de PII..." -ForegroundColor Cyan
try {
    $piiTest = python -c @"
import pandas as pd
from src.security_advanced import PIIDetector

df = pd.DataFrame({
    'cpf': ['123.456.789-00', '987.654.321-11'],
    'email': ['test@example.com', 'user@domain.com'],
    'valor': [100, 200]
})

detector = PIIDetector()
report = detector.scan_dataframe(df)
print(f'PII detectadas: {report[\"pii_columns_detected\"]}')
exit(0 if report['pii_columns_detected'] >= 2 else 1)
"@ 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        $piiCount = ($piiTest | Select-String "PII detectadas: (\d+)").Matches.Groups[1].Value
        Show-Result "PII Detection" $true "Detectadas $piiCount colunas com PII"
    } else {
        Show-Result "PII Detection" $false "Falha na deteccao de PII"
    }
} catch {
    Show-Result "PII Detection" $false "Erro ao executar teste de PII"
}

# Teste 4: Encryption/Decryption
Write-Host "Teste 4/$TotalTests : Testar encriptacao/desencriptacao..." -ForegroundColor Cyan
try {
    $encryptTest = python -c @"
import pandas as pd
from src.security_advanced import DataEncryptor

df = pd.DataFrame({'cpf': ['123.456.789-00', '987.654.321-11']})
encryptor = DataEncryptor()

# Encriptar
df_enc = encryptor.encrypt_dataframe(df, ['cpf'])

# Verificar que está encriptado (diferente do original)
encrypted = df_enc['cpf'].iloc[0] != '123.456.789-00'

# Desencriptar
df_dec = encryptor.decrypt_dataframe(df_enc, ['cpf'])

# Verificar que voltou ao original
decrypted_ok = df_dec['cpf'].iloc[0] == '123.456.789-00'

if encrypted and decrypted_ok:
    print('Encryption OK')
    exit(0)
else:
    exit(1)
"@ 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Show-Result "Encryption" $true "Encriptacao e desencriptacao funcionando"
    } else {
        Show-Result "Encryption" $false "Erro no processo de encriptacao"
    }
} catch {
    Show-Result "Encryption" $false "Erro ao executar teste de encriptacao"
}

# Teste 5: RBAC Permissions
Write-Host "Teste 5/$TotalTests : Testar controle de acesso RBAC..." -ForegroundColor Cyan
try {
    $rbacTest = python -c @"
from src.security_advanced import RBACManager

rbac = RBACManager()

# Admin deve ter acesso total
admin_ok, _ = rbac.check_permission('admin@empresa.com', 'gold/acoes', 'write')

# Analista deve ter apenas leitura
analyst_read, _ = rbac.check_permission('analista@empresa.com', 'gold/acoes', 'read')
analyst_write, _ = rbac.check_permission('analista@empresa.com', 'gold/acoes', 'write')

# Viewer não deve ter acesso a bronze
viewer_denied, _ = rbac.check_permission('viewer@empresa.com', 'bronze/raw', 'read')

if admin_ok and analyst_read and not analyst_write and not viewer_denied:
    print('RBAC OK: 4/4 checks passed')
    exit(0)
else:
    print(f'RBAC FAIL: admin={admin_ok}, analyst_r={analyst_read}, analyst_w={not analyst_write}, viewer={not viewer_denied}')
    exit(1)
"@ 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Show-Result "RBAC" $true "Controle de acesso funcionando corretamente"
    } else {
        Show-Result "RBAC" $false "Problema no controle de acesso: $rbacTest"
    }
} catch {
    Show-Result "RBAC" $false "Erro ao executar teste RBAC"
}

# Teste 6: Audit Logging
Write-Host "Teste 6/$TotalTests : Testar audit logging..." -ForegroundColor Cyan
try {
    $auditTest = python -c @"
from src.security_advanced import AuditLogger
import os

logger = AuditLogger()

# Registrar alguns acessos
logger.log_access('user1@test.com', 'gold/acoes', 'read', status='success')
logger.log_access('user2@test.com', 'bronze/raw', 'write', status='denied')

# Verificar se arquivo foi criado
if logger.audit_file.exists():
    print(f'Audit log criado: {logger.audit_file}')
    
    # Gerar relatório
    report = logger.generate_audit_report(days=1)
    if report['total_accesses'] >= 2:
        print(f'Relatorio OK: {report[\"total_accesses\"]} acessos')
        exit(0)
    else:
        exit(1)
else:
    exit(1)
"@ 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Show-Result "Audit Logging" $true "Logs de auditoria sendo gerados"
    } else {
        Show-Result "Audit Logging" $false "Problema ao gerar logs de auditoria"
    }
} catch {
    Show-Result "Audit Logging" $false "Erro ao executar teste de auditoria"
}

# Teste 7: SecurityManager Integrado
Write-Host "Teste 7/$TotalTests : Testar SecurityManager completo..." -ForegroundColor Cyan
try {
    $securityTest = python -c @"
import pandas as pd
from src.security_advanced import SecurityManager

df = pd.DataFrame({
    'id': [1, 2],
    'cpf': ['123.456.789-00', '987.654.321-11'],
    'email': ['test@example.com', 'user@domain.com'],
    'valor': [1000, 2000]
})

sec_manager = SecurityManager()

try:
    # Tentar salvar com usuario autorizado
    df_secured, report = sec_manager.secure_dataframe(
        df, 
        user='engenheiro@empresa.com', 
        resource='gold/acoes',
        auto_encrypt=True
    )
    
    if report['pii_scan']['pii_columns_detected'] >= 2:
        print(f'SecurityManager OK: {len(report[\"encrypted_columns\"])} colunas encriptadas')
        exit(0)
    else:
        exit(1)
        
except PermissionError as e:
    print(f'Permissao negada (esperado para alguns users): {e}')
    exit(1)
"@ 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Show-Result "SecurityManager" $true "Sistema de seguranca integrado funcionando"
    } else {
        Show-Result "SecurityManager" $false "Problema no SecurityManager integrado"
    }
} catch {
    Show-Result "SecurityManager" $false "Erro ao executar teste integrado"
}

# Resumo final
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  RESUMO DOS TESTES" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Total de testes: $TotalTests" -ForegroundColor White
Write-Host "Sucessos:        " -NoNewline; Write-Host ($TotalTests - $ErrorCount) -ForegroundColor Green
Write-Host "Falhas:          " -NoNewline; Write-Host $ErrorCount -ForegroundColor Red
Write-Host ""

# Listar arquivos criados
Write-Host "Arquivos criados pelo sistema:" -ForegroundColor Cyan
if (Test-Path "data/.encryption_key") {
    Write-Host "  - data/.encryption_key" -ForegroundColor Gray
}
if (Test-Path "data/rbac_config.json") {
    Write-Host "  - data/rbac_config.json" -ForegroundColor Gray
}
if (Test-Path "data/audit_logs") {
    $auditFiles = Get-ChildItem "data/audit_logs" -Filter "*.jsonl" | Select-Object -First 3
    foreach ($file in $auditFiles) {
        Write-Host "  - data/audit_logs/$($file.Name)" -ForegroundColor Gray
    }
}
Write-Host ""

if ($ErrorCount -eq 0) {
    Write-Host "RESULTADO: Sistema de Seguranca PASSOU" -ForegroundColor Green -BackgroundColor Black
    Write-Host ""
    Write-Host "Componentes validados:" -ForegroundColor Cyan
    Write-Host "  - PII Detection automatico (CPF, email, cartao, etc)" -ForegroundColor White
    Write-Host "  - Encryption/Decryption com Fernet (AES)" -ForegroundColor White
    Write-Host "  - RBAC (Role-Based Access Control)" -ForegroundColor White
    Write-Host "  - Audit Logging (rastreamento de acessos)" -ForegroundColor White
    Write-Host "  - SecurityManager (integracao completa)" -ForegroundColor White
    Write-Host ""
    Write-Host "Proximo passo: Integrar nos notebooks" -ForegroundColor Yellow
    exit 0
} else {
    Write-Host "RESULTADO: Alguns testes FALHARAM" -ForegroundColor Red -BackgroundColor Black
    Write-Host ""
    Write-Host "Verifique os erros acima e corrija antes de continuar" -ForegroundColor Yellow
    exit 1
}
