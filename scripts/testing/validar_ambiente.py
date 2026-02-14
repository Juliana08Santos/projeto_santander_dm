#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de Validação Completa do Ambiente
Testa todas as dependências, conexões e configurações
"""

import sys
import os
import subprocess
import importlib
import socket
from typing import Dict, List, Tuple
import time
import io

# Configurar encoding UTF-8 para Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

class ValidadorAmbiente:
    """Valida ambiente antes de rodar o projeto"""
    
    def __init__(self):
        self.resultados = []
        self.erros = []
        self.avisos = []
    
    def adicionar_resultado(self, teste: str, passou: bool, mensagem: str):
        """Adiciona resultado de teste"""
        self.resultados.append({
            'teste': teste,
            'passou': passou,
            'mensagem': mensagem
        })
        
        if passou:
            print(f"[OK] {teste}: OK")
        else:
            print(f"[ERRO] {teste}: FALHOU - {mensagem}")
            self.erros.append(f"{teste}: {mensagem}")
    
    def verificar_python(self) -> bool:
        """Verifica versão do Python"""
        versao = sys.version_info
        if versao.major == 3 and versao.minor >= 11:
            self.adicionar_resultado(
                "Versão Python", 
                True, 
                f"Python {versao.major}.{versao.minor}.{versao.micro}"
            )
            return True
        else:
            self.adicionar_resultado(
                "Versão Python",
                False,
                f"Requer Python 3.11+, encontrado {versao.major}.{versao.minor}"
            )
            return False
    
    def verificar_dependencias(self) -> bool:
        """Verifica dependências Python instaladas"""
        dependencias = [
            'pandas',
            'numpy',
            'kafka',
            'yfinance',
            'requests',
            'psycopg2',
            'sqlalchemy',
            'great_expectations',
            'pytest'
        ]
        
        todas_ok = True
        for dep in dependencias:
            try:
                importlib.import_module(dep)
                self.adicionar_resultado(f"Biblioteca {dep}", True, "Instalada")
            except ImportError:
                self.adicionar_resultado(f"Biblioteca {dep}", False, "Não encontrada")
                todas_ok = False
        
        return todas_ok
    
    def verificar_docker(self) -> bool:
        """Verifica se Docker está rodando"""
        try:
            resultado = subprocess.run(
                ['docker', 'ps'],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if resultado.returncode == 0:
                linhas = resultado.stdout.strip().split('\n')
                containers = len(linhas) - 1  # Remove header
                self.adicionar_resultado(
                    "Docker",
                    True,
                    f"Rodando ({containers} containers)"
                )
                return True
            else:
                self.adicionar_resultado("Docker", False, "Não está rodando")
                return False
                
        except (subprocess.TimeoutExpired, FileNotFoundError):
            self.adicionar_resultado("Docker", False, "Não instalado ou não encontrado")
            return False
    
    def verificar_portas(self) -> bool:
        """Verifica se portas necessárias estão disponíveis"""
        portas = {
            5432: 'PostgreSQL',
            9092: 'Kafka',
            9000: 'MinIO',
            3000: 'Grafana',
            9090: 'Prometheus'
        }
        
        todas_ok = True
        for porta, servico in portas.items():
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            resultado = sock.connect_ex(('localhost', porta))
            sock.close()
            
            if resultado == 0:
                self.adicionar_resultado(
                    f"Porta {porta} ({servico})",
                    True,
                    "Serviço respondendo"
                )
            else:
                self.adicionar_resultado(
                    f"Porta {porta} ({servico})",
                    False,
                    "Serviço não disponível"
                )
                todas_ok = False
        
        return todas_ok
    
    def verificar_estrutura_diretorios(self) -> bool:
        """Verifica estrutura de diretórios necessária"""
        diretorios = [
            'src',
            'tests',
            'data',
            'data/benchmarks',
            'data/quality',
            'scripts/setup',
            'scripts/testing',
            'configs/grafana/dashboards'
        ]
        
        todas_ok = True
        for diretorio in diretorios:
            if os.path.exists(diretorio):
                self.adicionar_resultado(f"Diretório {diretorio}", True, "Existe")
            else:
                self.adicionar_resultado(f"Diretório {diretorio}", False, "Não encontrado")
                todas_ok = False
                # Criar diretório automaticamente
                try:
                    os.makedirs(diretorio, exist_ok=True)
                    print(f"  → Criado automaticamente: {diretorio}")
                except Exception as e:
                    print(f"  → Erro ao criar: {e}")
        
        return todas_ok
    
    def verificar_arquivos_config(self) -> bool:
        """Verifica arquivos de configuração necessários"""
        arquivos = [
            'config.py',
            'docker-compose.yml',
            'requirements.txt',
            '.env'
        ]
        
        todas_ok = True
        for arquivo in arquivos:
            if os.path.exists(arquivo):
                self.adicionar_resultado(f"Arquivo {arquivo}", True, "Encontrado")
            else:
                self.adicionar_resultado(f"Arquivo {arquivo}", False, "Não encontrado")
                if arquivo == '.env':
                    self.avisos.append("Arquivo .env não encontrado - criar a partir do .env.example")
                todas_ok = False
        
        return todas_ok
    
    def testar_conexao_kafka(self) -> bool:
        """Testa conexão com Kafka"""
        try:
            from kafka import KafkaProducer
            
            produtor = KafkaProducer(
                bootstrap_servers='localhost:9092',
                request_timeout_ms=5000
            )
            produtor.close()
            
            self.adicionar_resultado("Conexão Kafka", True, "Conectado com sucesso")
            return True
            
        except Exception as e:
            self.adicionar_resultado("Conexão Kafka", False, str(e))
            return False
    
    def testar_conexao_postgres(self) -> bool:
        """Testa conexão com PostgreSQL"""
        try:
            import psycopg2
            from dotenv import load_dotenv
            load_dotenv()
            
            conn = psycopg2.connect(
                host=os.getenv('POSTGRES_HOST', 'localhost'),
                port=int(os.getenv('POSTGRES_PORT', 5432)),
                database=os.getenv('POSTGRES_DB', 'santander_stocks'),
                user=os.getenv('POSTGRES_USER', 'postgres'),
                password=os.getenv('POSTGRES_PASSWORD', 'postgres'),
                connect_timeout=5
            )
            conn.close()
            
            self.adicionar_resultado("Conexão PostgreSQL", True, "Conectado com sucesso")
            return True
            
        except Exception as e:
            self.adicionar_resultado("Conexão PostgreSQL", False, str(e))
            return False
    
    def executar_validacao_completa(self) -> Dict:
        """Executa validação completa do ambiente"""
        print("\n" + "="*60)
        print("VALIDAÇÃO DE AMBIENTE - Pipeline Santander")
        print("="*60 + "\n")
        
        # Testes básicos
        print("\n[1/6] Verificando Python...")
        self.verificar_python()
        
        print("\n[2/6] Verificando dependências...")
        self.verificar_dependencias()
        
        print("\n[3/6] Verificando Docker...")
        self.verificar_docker()
        
        print("\n[4/6] Verificando estrutura de diretórios...")
        self.verificar_estrutura_diretorios()
        
        print("\n[5/6] Verificando arquivos de configuração...")
        self.verificar_arquivos_config()
        
        print("\n[6/6] Testando conexões de serviços...")
        self.verificar_portas()
        self.testar_conexao_kafka()
        self.testar_conexao_postgres()
        
        # Resumo
        print("\n" + "="*60)
        print("RESUMO DA VALIDAÇÃO")
        print("="*60)
        
        total = len(self.resultados)
        passou = sum(1 for r in self.resultados if r['passou'])
        falhou = total - passou
        
        print(f"\nTotal de testes: {total}")
        print(f"Passou: {passou}")
        print(f"Falhou: {falhou}")
        
        if falhou > 0:
            print("\n[AVISO] ERROS ENCONTRADOS:")
            for erro in self.erros:
                print(f"  • {erro}")
        
        if self.avisos:
            print("\n[AVISO] AVISOS:")
            for aviso in self.avisos:
                print(f"  • {aviso}")
        
        if falhou == 0:
            print("\n[OK] Ambiente válido! Pode prosseguir com a execução.")
            return {'status': 'ok', 'erros': []}
        else:
            print("\n[ERRO] Ambiente com problemas. Corrija os erros acima antes de prosseguir.")
            return {'status': 'erro', 'erros': self.erros}


def main():
    """Função principal"""
    validador = ValidadorAmbiente()
    resultado = validador.executar_validacao_completa()
    
    # Exit code baseado no resultado
    sys.exit(0 if resultado['status'] == 'ok' else 1)


if __name__ == '__main__':
    main()
