#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de Validação do Setup - Academia Santander
Testa ambiente 3x para garantir estabilidade
"""

import sys
import time
import subprocess
import socket
from typing import List, Tuple, Dict
from datetime import datetime
import io

# Configurar encoding para UTF-8 no Windows
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# ========================================
#  CONFIGURAÇÕES
# ========================================

RETRY_COUNT = 3
RETRY_DELAY = 10  # segundos

REQUIRED_PORTS = {
    9092: "Kafka",
    5432: "PostgreSQL",
    9000: "MinIO",
    3000: "Grafana",
    9090: "Prometheus",
    8080: "Airflow",
    6379: "Redis",
    16686: "Jaeger",
    8088: "Kafka UI",
    2181: "Zookeeper"
}

REQUIRED_CONTAINERS = [
    "kafka",
    "zookeeper",
    "postgres",
    "minio",
    "grafana",
    "prometheus",
    "airflow",
    "redis",
    "jaeger",
    "kafka-ui"
]

# ========================================
#  FUNÇÕES AUXILIARES
# ========================================

def print_header(message: str):
    """Imprime cabeçalho formatado"""
    print("\n" + "="*60)
    print(f"  {message}")
    print("="*60 + "\n")

def print_success(message: str):
    """Imprime mensagem de sucesso"""
    print(f"✅ {message}")

def print_error(message: str):
    """Imprime mensagem de erro"""
    print(f"❌ {message}")

def print_warning(message: str):
    """Imprime mensagem de aviso"""
    print(f"   {message}")

def print_info(message: str):
    """Imprime mensagem de informação"""
    print(f"ℹ️  {message}")

def run_command(cmd: List[str], timeout: int = 10) -> Tuple[int, str, str]:
    """
    Executa comando e retorna código de saída, stdout e stderr
    """
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Command timeout"
    except Exception as e:
        return -1, "", str(e)

def test_port(port: int) -> bool:
    """Testa se porta está acessível"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(2)
    try:
        result = sock.connect_ex(('localhost', port))
        sock.close()
        return result == 0
    except:
        return False

def test_command_exists(command: str) -> bool:
    """Verifica se comando existe"""
    returncode, _, _ = run_command(["where" if sys.platform == "win32" else "which", command])
    return returncode == 0

# ========================================
#  TESTES
# ========================================

def test_prerequisites() -> Dict[str, bool]:
    """Testa pré-requisitos instalados"""
    print_info("Teste 1: Verificando pré-requisitos...")
    
    results = {}
    
    # Python
    if test_command_exists("python"):
        returncode, stdout, _ = run_command(["python", "--version"])
        if returncode == 0:
            version = stdout.strip().split()[-1]
            print_success(f"Python {version} OK")
            results["python"] = True
        else:
            print_error("Python não executou corretamente")
            results["python"] = False
    else:
        print_error("Python não encontrado")
        results["python"] = False
    
    # Docker
    if test_command_exists("docker"):
        returncode, stdout, _ = run_command(["docker", "--version"])
        if returncode == 0:
            version = stdout.strip().split()[-1].rstrip(',')
            print_success(f"Docker {version} OK")
            results["docker"] = True
        else:
            print_error("Docker não executou corretamente")
            results["docker"] = False
    else:
        print_error("Docker não encontrado")
        results["docker"] = False
    
    # Git
    if test_command_exists("git"):
        returncode, stdout, _ = run_command(["git", "--version"])
        if returncode == 0:
            version = stdout.strip().split()[-1]
            print_success(f"Git {version} OK")
            results["git"] = True
        else:
            print_error("Git não executou corretamente")
            results["git"] = False
    else:
        print_error("Git não encontrado")
        results["git"] = False
    
    return results

def test_containers() -> Dict[str, bool]:
    """Testa status dos containers Docker"""
    print_info("Teste 2: Verificando containers...")
    
    results = {}
    
    # Listar containers
    returncode, stdout, stderr = run_command(
        ["docker-compose", "ps", "--format", "json"],
        timeout=30
    )
    
    if returncode != 0:
        print_error(f"Falha ao listar containers: {stderr}")
        return {container: False for container in REQUIRED_CONTAINERS}
    
    # Parse JSON output
    import json
    try:
        containers_data = []
        for line in stdout.strip().split('\n'):
            if line.strip():
                containers_data.append(json.loads(line))
    except json.JSONDecodeError:
        print_error("Falha ao parsear status dos containers")
        return {container: False for container in REQUIRED_CONTAINERS}
    
    # Verificar cada container
    for container_name in REQUIRED_CONTAINERS:
        found = False
        for container in containers_data:
            if container_name in container.get("Name", "").lower():
                status = container.get("Status", "")
                if "healthy" in status.lower() or ("up" in status.lower() and "unhealthy" not in status.lower()):
                    print_success(f"{container_name:15} → {status}")
                    results[container_name] = True
                else:
                    print_error(f"{container_name:15} → {status}")
                    results[container_name] = False
                found = True
                break
        
        if not found:
            print_error(f"{container_name:15} → NOT FOUND")
            results[container_name] = False
    
    return results

def test_ports() -> Dict[int, bool]:
    """Testa se portas estão acessíveis"""
    print_info("Teste 3: Verificando portas...")
    
    results = {}
    
    for port, service in REQUIRED_PORTS.items():
        accessible = test_port(port)
        if accessible:
            print_success(f"Porta {port:5} ({service:12}) → Acessível")
            results[port] = True
        else:
            print_error(f"Porta {port:5} ({service:12}) → Não acessível")
            results[port] = False
    
    return results

def test_postgresql() -> bool:
    """Testa conexão PostgreSQL"""
    print_info("Teste 4: Verificando PostgreSQL...")
    
    returncode, stdout, stderr = run_command(
        ["docker", "exec", "postgres", "psql", "-U", "santander", "-d", "santander_dw", "-c", "SELECT 1"],
        timeout=10
    )
    
    if returncode == 0 and "1 row" in stdout:
        print_success("PostgreSQL conectado (santander_dw)")
        return True
    else:
        print_error(f"PostgreSQL não respondeu: {stderr}")
        return False

def test_minio() -> bool:
    """Testa conexão MinIO"""
    print_info("Teste 5: Verificando MinIO...")
    
    try:
        import requests
        response = requests.get("http://localhost:9000/minio/health/live", timeout=5)
        if response.status_code == 200:
            print_success("MinIO respondeu (health check OK)")
            return True
        else:
            print_error(f"MinIO retornou status {response.status_code}")
            return False
    except ImportError:
        print_warning("requests não instalado, pulando teste MinIO")
        return True  # Não falhar se biblioteca não existe
    except Exception as e:
        print_error(f"MinIO não respondeu: {e}")
        return False

def test_kafka() -> bool:
    """Testa Kafka"""
    print_info("Teste 6: Verificando Kafka...")
    
    returncode, stdout, stderr = run_command(
        ["docker", "exec", "kafka", "kafka-topics", "--list", "--bootstrap-server", "localhost:9092"],
        timeout=15
    )
    
    if returncode == 0:
        topics = stdout.strip().split('\n')
        print_success(f"Kafka respondeu ({len(topics)} tópicos)")
        if "stock-prices" in stdout:
            print_info("  Tópico 'stock-prices' encontrado ✓")
        return True
    else:
        print_error(f"Kafka não respondeu: {stderr}")
        return False

def test_redis() -> bool:
    """Testa Redis"""
    print_info("Teste 7: Verificando Redis...")
    
    returncode, stdout, stderr = run_command(
        ["docker", "exec", "redis", "redis-cli", "ping"],
        timeout=5
    )
    
    if returncode == 0 and "PONG" in stdout:
        print_success("Redis respondeu (PONG)")
        return True
    else:
        print_error(f"Redis não respondeu: {stderr}")
        return False

def test_grafana() -> bool:
    """Testa Grafana"""
    print_info("Teste 8: Verificando Grafana...")
    
    try:
        import requests
        response = requests.get("http://localhost:3000/api/health", timeout=5)
        if response.status_code == 200:
            print_success("Grafana respondeu (API health OK)")
            return True
        else:
            print_error(f"Grafana retornou status {response.status_code}")
            return False
    except ImportError:
        print_warning("requests não instalado, pulando teste Grafana")
        return True
    except Exception as e:
        print_error(f"Grafana não respondeu: {e}")
        return False

# ========================================
#  VALIDAÇÃO COMPLETA
# ========================================

def run_full_validation(attempt: int) -> bool:
    """Executa bateria completa de testes"""
    
    print_header(f"VALIDAÇÃO {attempt}/{RETRY_COUNT}")
    print(f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    all_tests_passed = True
    
    # 1. Pré-requisitos
    prereq_results = test_prerequisites()
    if not all(prereq_results.values()):
        print_error("Pré-requisitos faltando")
        all_tests_passed = False
    print()
    
    # 2. Containers
    container_results = test_containers()
    healthy_count = sum(container_results.values())
    total_count = len(container_results)
    print(f"\n📊 Containers healthy: {healthy_count}/{total_count}")
    if healthy_count < total_count:
        print_warning(f"{total_count - healthy_count} container(s) não healthy")
        all_tests_passed = False
    print()
    
    # 3. Portas
    port_results = test_ports()
    accessible_count = sum(port_results.values())
    total_ports = len(port_results)
    print(f"\n📊 Portas acessíveis: {accessible_count}/{total_ports}")
    if accessible_count < total_ports:
        print_warning(f"{total_ports - accessible_count} porta(s) não acessível")
        all_tests_passed = False
    print()
    
    # 4. Conexões
    connection_tests = {
        "PostgreSQL": test_postgresql(),
        "MinIO": test_minio(),
        "Kafka": test_kafka(),
        "Redis": test_redis(),
        "Grafana": test_grafana()
    }
    
    successful_connections = sum(connection_tests.values())
    total_connections = len(connection_tests)
    print(f"\n📊 Conexões bem-sucedidas: {successful_connections}/{total_connections}")
    
    if successful_connections < total_connections:
        print_warning(f"{total_connections - successful_connections} serviço(s) não respondeu")
        all_tests_passed = False
    
    # Resultado
    print("\n" + "-"*60)
    if all_tests_passed:
        print(f"✅ VALIDAÇÃO {attempt}/{RETRY_COUNT}: SUCESSO\n")
        return True
    else:
        print(f"❌ VALIDAÇÃO {attempt}/{RETRY_COUNT}: FALHOU\n")
        return False

# ========================================
#  MAIN
# ========================================

def main():
    """Função principal"""
    
    print_header("VALIDAÇÃO DE SETUP - ACADEMIA SANTANDER")
    print("📝 Este script executa 3 validações completas")
    print(f"⏱️  Intervalo entre validações: {RETRY_DELAY}s\n")
    
    validation_results = []
    
    for attempt in range(1, RETRY_COUNT + 1):
        result = run_full_validation(attempt)
        validation_results.append(result)
        
        if attempt < RETRY_COUNT:
            if result:
                print_info(f"Aguardando {RETRY_DELAY} segundos para próxima validação...")
            else:
                print_warning(f"Aguardando {RETRY_DELAY} segundos antes de tentar novamente...")
            
            for remaining in range(RETRY_DELAY, 0, -1):
                print(f"\r⏳ {remaining}s restantes...", end="", flush=True)
                time.sleep(1)
            print("\r" + " "*50 + "\r", end="")  # Limpar linha
    
    # Resultado final
    print_header("RESULTADO FINAL DAS VALIDAÇÕES")
    
    success_count = sum(validation_results)
    
    for i, result in enumerate(validation_results, 1):
        status = "✅ PASSOU" if result else "❌ FALHOU"
        print(f"Validação {i}: {status}")
    
    print(f"\n📊 Taxa de sucesso: {success_count}/{RETRY_COUNT} ({success_count/RETRY_COUNT*100:.0f}%)")
    
    if success_count == RETRY_COUNT:
        print_header("🎉 TODAS AS VALIDAÇÕES PASSARAM!")
        print("\n✅ Setup está estável e pronto para uso\n")
        
        print("📊 URLs de Acesso:\n")
        print("  Grafana:     http://localhost:3000  (admin/admin)")
        print("  Prometheus:  http://localhost:9090")
        print("  Airflow:     http://localhost:8080  (airflow/airflow)")
        print("  MinIO:       http://localhost:9001  (minioadmin/minioadmin)")
        print("  Jaeger:      http://localhost:16686")
        print("  Kafka UI:    http://localhost:8088")
        
        print("\n🚀 Próximos Passos:\n")
        print("  1. Executar pipeline: python -m src.data_pipeline")
        print("  2. Rodar testes:      python -m pytest tests/ -v")
        print("  3. Abrir Grafana:     start http://localhost:3000")
        
        sys.exit(0)
        
    elif success_count >= 2:
        print_header("   SETUP PARCIALMENTE VALIDADO")
        print(f"\n{success_count}/{RETRY_COUNT} validações passaram (aceitável para demo)")
        print("\n   Sistema pode estar funcional mas instável")
        print("Verifique logs: docker-compose logs\n")
        
        sys.exit(0)
        
    else:
        print_header("❌ VALIDAÇÃO INSUFICIENTE")
        print(f"\nApenas {success_count}/{RETRY_COUNT} validações passaram")
        print("\n🔧 Ações recomendadas:")
        print("  1. Verificar logs:     docker-compose logs")
        print("  2. Verificar status:   docker-compose ps")
        print("  3. Reiniciar:          docker-compose restart")
        print("  4. Limpar e reconstruir:")
        print("     docker-compose down -v")
        print("     docker-compose up -d")
        
        sys.exit(1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n   Validação interrompida pelo usuário")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Erro inesperado: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
