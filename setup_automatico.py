"""
SCRIPT DE SETUP AUTOMATIZADO PARA BANCA
Executa todos os passos necessários para rodar o projeto
"""
import subprocess
import sys
import time
from pathlib import Path

def print_step(step, message):
    """Imprime mensagem formatada"""
    print(f"\n{'='*70}")
    print(f"PASSO {step}: {message}")
    print('='*70)

def run_command(cmd, check=True, shell=True):
    """Executa comando e retorna resultado"""
    try:
        result = subprocess.run(
            cmd,
            shell=shell,
            check=check,
            capture_output=True,
            text=True
        )
        return result.returncode == 0, result.stdout
    except subprocess.CalledProcessError as e:
        return False, e.stderr

def check_docker():
    """Verifica se Docker está instalado e rodando"""
    print_step(1, "Verificando Docker")
    
    success, output = run_command("docker --version", check=False)
    if not success:
        print("[ERRO] Docker não está instalado!")
        print("       Instale: https://www.docker.com/products/docker-desktop")
        return False
    
    print(f"[OK] Docker instalado: {output.strip()}")
    
    # Verificar se Docker está rodando
    success, _ = run_command("docker ps", check=False)
    if not success:
        print("[ERRO] Docker não está rodando!")
        print("       Abra Docker Desktop e aguarde iniciar")
        return False
    
    print("[OK] Docker rodando")
    return True

def check_python():
    """Verifica versão do Python"""
    print_step(2, "Verificando Python")
    
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 11):
        print(f"[ERRO] Python {version.major}.{version.minor} encontrado")
        print("       Requer Python 3.11+")
        print("       Download: https://www.python.org/downloads/")
        return False
    
    print(f"[OK] Python {version.major}.{version.minor}.{version.micro}")
    return True

def install_requirements():
    """Instala dependências Python"""
    print_step(3, "Instalando dependências Python")
    
    req_file = Path("requirements.txt")
    if not req_file.exists():
        print("[ERRO] requirements.txt não encontrado!")
        return False
    
    print("Instalando pacotes Python (pode demorar 2-3 minutos)...")
    success, output = run_command(
        f"{sys.executable} -m pip install -r requirements.txt",
        check=False
    )
    
    if not success:
        print("[ERRO] Falha ao instalar dependências")
        print(output)
        return False
    
    print("[OK] Dependências instaladas")
    return True

def start_docker_compose():
    """Inicia containers Docker"""
    print_step(4, "Iniciando containers Docker")
    
    compose_file = Path("docker-compose.yml")
    if not compose_file.exists():
        print("[ERRO] docker-compose.yml não encontrado!")
        return False
    
    print("Iniciando 9 containers (pode demorar 2-3 minutos)...")
    success, output = run_command("docker compose up -d", check=False)
    
    if not success:
        print("[ERRO] Falha ao iniciar containers")
        print(output)
        return False
    
    print("[OK] Containers iniciados")
    print("\nAguardando 60 segundos para serviços estabilizarem...")
    
    for i in range(60, 0, -10):
        print(f"   {i} segundos restantes...")
        time.sleep(10)
    
    return True

def validate_services():
    """Valida se todos os serviços estão rodando"""
    print_step(5, "Validando serviços")
    
    services = {
        "kafka": "9092",
        "zookeeper": "2181",
        "minio": "9000",
        "postgres": "5432",
        "prometheus": "9090",
        "grafana": "3000",
        "airflow": "8080"
    }
    
    all_ok = True
    for service, port in services.items():
        # Verificar se container está rodando
        success, output = run_command(
            f"docker ps --filter name={service} --format '{{{{.Names}}}}'",
            check=False
        )
        
        if service in output:
            print(f"[OK] {service.capitalize()} (porta {port})")
        else:
            print(f"[ERRO] {service.capitalize()} não está rodando")
            all_ok = False
    
    return all_ok

def run_validation_script():
    """Executa script de validação completo"""
    print_step(6, "Executando validação completa")
    
    val_script = Path("scripts/testing/validar_ambiente.py")
    if val_script.exists():
        print("Executando validações detalhadas...\n")
        success, output = run_command(
            f"{sys.executable} scripts/testing/validar_ambiente.py",
            check=False
        )
        print(output)
        return success
    else:
        print("[AVISO] Script de validação não encontrado")
        return True

def show_access_info():
    """Mostra informações de acesso"""
    print_step(7, "SETUP CONCLUÍDO!")
    
    print("\n[SUCESSO] Ambiente está pronto para uso!\n")
    print("=" * 70)
    print("PRÓXIMOS PASSOS:")
    print("=" * 70)
    
    print("\n1. EXECUTAR PIPELINE:")
    print("   python processar_kafka_minio_refactored.py")
    
    print("\n2. EXECUTAR TESTES E2E:")
    print("   python test_e2e_completo.py")
    
    print("\n3. ACESSAR INTERFACES WEB:")
    print("   MinIO:      http://localhost:9001  (minioadmin/minioadmin)")
    print("   Grafana:    http://localhost:3000  (admin/admin)")
    print("   Prometheus: http://localhost:9090")
    print("   Airflow:    http://localhost:8080  (airflow/airflow)")
    
    print("\n" + "=" * 70)

def main():
    """Função principal"""
    print("""
    ══════════════════════════════════════════════════════════════════
    SETUP AUTOMATIZADO - ACADEMIA SANTANDER
    Desafio de Engenharia de Dados
    ══════════════════════════════════════════════════════════════════
    
    Este script irá:
    1. Verificar requisitos (Docker, Python)
    2. Instalar dependências Python
    3. Iniciar containers Docker (9 serviços)
    4. Validar funcionamento end-to-end
    
    Tempo estimado: 5-7 minutos
    ══════════════════════════════════════════════════════════════════
    """)
    
    input("\nPressione ENTER para começar...")
    
    # Executar passos
    steps = [
        ("Verificar Docker", check_docker),
        ("Verificar Python", check_python),
        ("Instalar dependências", install_requirements),
        ("Iniciar containers", start_docker_compose),
        ("Validar serviços", validate_services),
        ("Executar validações", run_validation_script)
    ]
    
    for step_name, step_func in steps:
        if not step_func():
            print(f"\n[ERRO] Falha no passo: {step_name}")
            print("\nConsulte SETUP_BANCA.md para troubleshooting")
            sys.exit(1)
    
    show_access_info()
    
    print("\n[DICA] Para demonstração na banca, execute:")
    print("       python processar_kafka_minio_refactored.py")
    print("       (Duração: ~20 segundos para processar 61k mensagens)\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n[CANCELADO] Setup interrompido pelo usuário")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERRO INESPERADO] {e}")
        print("\nConsulte SETUP_BANCA.md para troubleshooting")
        sys.exit(1)
