"""Script para validar PostgreSQL"""
import psycopg2
from psycopg2 import sql
import sys

print("\n========================================")
print("  PASSO 4/6: Validar PostgreSQL")
print("========================================\n")

try:
    # Conectar ao PostgreSQL
    conn = psycopg2.connect(
        host="localhost",
        port=5432,
        database="santander_stocks",
        user="admin",
        password="admin123"
    )
    cursor = conn.cursor()
    print("✅ Conectado ao PostgreSQL (localhost:5432)")
    print("   Database: santander_stocks")
    
    # Verificar versão do PostgreSQL
    cursor.execute("SELECT version();")
    version = cursor.fetchone()[0]
    print(f"\n📊 Versão: {version.split(',')[0]}")
    
    # Verificar extensão TimescaleDB
    cursor.execute("SELECT extname, extversion FROM pg_extension WHERE extname = 'timescaledb';")
    result = cursor.fetchone()
    if result:
        print(f"✅ TimescaleDB: versão {result[1]}")
    else:
        print("⚠️  TimescaleDB: não instalado")
    
    # Listar todas as tabelas
    cursor.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public'
        ORDER BY table_name;
    """)
    tables = cursor.fetchall()
    
    print(f"\n📋 Tabelas encontradas: {len(tables)}")
    for table in tables:
        table_name = table[0]
        
        # Contar registros
        cursor.execute(sql.SQL("SELECT COUNT(*) FROM {};").format(
            sql.Identifier(table_name)
        ))
        count = cursor.fetchone()[0]
        
        print(f"   - {table_name}: {count} registros")
    
    # Verificar dados recentes
    print(f"\n🕒 Dados recentes:")
    tables_to_check = ['stock_prices', 'stocks', 'metrics']
    
    for table_name in tables_to_check:
        try:
            cursor.execute(sql.SQL("""
                SELECT COUNT(*) FROM {}
                WHERE timestamp > NOW() - INTERVAL '1 day';
            """).format(sql.Identifier(table_name)))
            count = cursor.fetchone()[0]
            print(f"   {table_name}: {count} registros (últimas 24h)")
        except Exception as e:
            print(f"   {table_name}: tabela não existe ou erro ({e})")
    
    cursor.close()
    conn.close()
    
    print("\n✅ SUCESSO: PostgreSQL validado!")
    print("\n========================================\n")
    
except Exception as e:
    print(f"\n❌ ERRO: {e}")
    print("\nVerificando se PostgreSQL está rodando...")
    print("Comando: docker ps | grep postgres")
    print("========================================\n")
    sys.exit(1)
