"""
Script de setup do banco de dados PostgreSQL
Cria o database, schemas e tabelas necessárias para o pipeline
"""

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import os
from dotenv import load_dotenv

load_dotenv()

# Configurações
POSTGRES_HOST = os.getenv('POSTGRES_HOST', 'localhost')
POSTGRES_PORT = int(os.getenv('POSTGRES_PORT', 5432))
POSTGRES_USER = os.getenv('POSTGRES_USER', 'postgres')
POSTGRES_PASSWORD = os.getenv('POSTGRES_PASSWORD', 'postgres')
DB_NAME = 'santander_stocks'

def criar_database():
    """Cria o banco de dados caso não exista"""
    
    print("="*60)
    print("SETUP DO BANCO DE DADOS")
    print("="*60)
    print()
    
    # Conecta ao postgres (database padrão)
    try:
        print(f"[1/3] Conectando ao PostgreSQL em {POSTGRES_HOST}:{POSTGRES_PORT}...")
        conn = psycopg2.connect(
            host=POSTGRES_HOST,
            port=POSTGRES_PORT,
            database='postgres',
            user=POSTGRES_USER,
            password=POSTGRES_PASSWORD
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        print("[OK] Conectado com sucesso")
        
    except Exception as e:
        print(f"[ERRO] Erro ao conectar: {e}")
        return False
    
    # Verifica se o banco já existe
    try:
        cursor.execute(
            f"SELECT 1 FROM pg_database WHERE datname = '{DB_NAME}'"
        )
        exists = cursor.fetchone()
        
        if exists:
            print(f"\n[2/3] Banco de dados '{DB_NAME}' já existe")
        else:
            print(f"\n[2/3] Criando banco de dados '{DB_NAME}'...")
            cursor.execute(f'CREATE DATABASE {DB_NAME}')
            print("[OK] Banco criado com sucesso")
        
    except Exception as e:
        print(f"[ERRO] Erro ao criar banco: {e}")
        cursor.close()
        conn.close()
        return False
    
    cursor.close()
    conn.close()
    
    # Conecta ao banco recém criado e cria as tabelas
    try:
        print(f"\n[3/3] Criando tabelas no banco '{DB_NAME}'...")
        conn = psycopg2.connect(
            host=POSTGRES_HOST,
            port=POSTGRES_PORT,
            database=DB_NAME,
            user=POSTGRES_USER,
            password=POSTGRES_PASSWORD
        )
        cursor = conn.cursor()
        
        # Cria a extensão TimescaleDB se disponível
        try:
            cursor.execute("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;")
            conn.commit()
            print("  • TimescaleDB ativado")
        except Exception as e:
            conn.rollback()
            print("  • TimescaleDB não disponível (ok para desenvolvimento)")
        
        # Tabela de dados de ações (camada bronze/silver)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS acoes_dados (
                id SERIAL PRIMARY KEY,
                ticker VARCHAR(20) NOT NULL,
                data_hora TIMESTAMP NOT NULL,
                preco_abertura DECIMAL(10, 2),
                preco_fechamento DECIMAL(10, 2),
                preco_maximo DECIMAL(10, 2),
                preco_minimo DECIMAL(10, 2),
                volume BIGINT,
                origem VARCHAR(50),
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.commit()
        print("  • Tabela 'acoes_dados' criada")
        
        # Tabela de métricas agregadas (camada gold)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS metricas_acoes (
                id SERIAL PRIMARY KEY,
                ticker VARCHAR(20) NOT NULL,
                data DATE NOT NULL,
                preco_medio DECIMAL(10, 2),
                volume_total BIGINT,
                volatilidade DECIMAL(10, 4),
                retorno_diario DECIMAL(10, 4),
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(ticker, data)
            );
        """)
        conn.commit()
        print("  • Tabela 'metricas_acoes' criada")
        
        # Tabela de qualidade de dados
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS qualidade_dados (
                id SERIAL PRIMARY KEY,
                data_execucao TIMESTAMP NOT NULL,
                total_registros INTEGER,
                registros_validos INTEGER,
                registros_invalidos INTEGER,
                taxa_qualidade DECIMAL(5, 2),
                detalhes JSONB,
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.commit()
        print("  • Tabela 'qualidade_dados' criada")
        
        # Índices para performance
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_acoes_ticker_data 
            ON acoes_dados(ticker, data_hora DESC);
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_metricas_ticker_data 
            ON metricas_acoes(ticker, data DESC);
        """)
        conn.commit()
        print("  • Índices criados")
        
        cursor.close()
        conn.close()
        
        print("\n[OK] Setup do banco concluído com sucesso!")
        print()
        return True
        
    except Exception as e:
        print(f"\n[ERRO] Erro ao criar tabelas: {e}")
        return False

if __name__ == '__main__':
    sucesso = criar_database()
    exit(0 if sucesso else 1)
