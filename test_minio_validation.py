"""Script para validar dados no MinIO"""
from minio import Minio
from minio.error import S3Error
import sys

print("\n========================================")
print("  PASSO 3/6: Validar MinIO")
print("========================================\n")

try:
    # Conectar ao MinIO
    client = Minio(
        "localhost:9000",
        access_key="minioadmin",
        secret_key="minioadmin",
        secure=False
    )
    print("✅ Conectado ao MinIO (localhost:9000)")
    
    # Listar buckets
    buckets = client.list_buckets()
    print(f"\n📦 Buckets encontrados: {len(buckets)}")
    
    for bucket in buckets:
        print(f"   - {bucket.name} (criado em {bucket.creation_date})")
        
        # Listar objetos no bucket
        try:
            objects = list(client.list_objects(bucket.name, recursive=True))
            print(f"     Arquivos: {len(objects)}")
            
            # Mostrar últimos 5 objetos
            for obj in objects[-5:]:
                size_mb = obj.size / (1024 * 1024)
                print(f"       • {obj.object_name} ({size_mb:.2f} MB)")
        except Exception as e:
            print(f"     Erro ao listar objetos: {e}")
    
    # Verificar buckets Bronze/Silver/Gold
    expected_buckets = ['bronze', 'silver', 'gold']
    existing = [b.name for b in buckets]
    
    print(f"\n🎯 Camadas Medallion:")
    for layer in expected_buckets:
        if layer in existing:
            print(f"   ✅ {layer.upper()} - OK")
        else:
            print(f"   ⚠️  {layer.upper()} - NÃO ENCONTRADO")
            # Criar bucket se não existir
            try:
                client.make_bucket(layer)
                print(f"      → Bucket '{layer}' criado!")
            except S3Error as e:
                if e.code == 'BucketAlreadyOwnedByYou':
                    print(f"      → Bucket '{layer}' já existe")
                else:
                    print(f"      → Erro ao criar: {e}")
    
    print("\n✅ SUCESSO: MinIO validado!")
    print("\n========================================\n")
    
except Exception as e:
    print(f"\n❌ ERRO: {e}")
    print("========================================\n")
    sys.exit(1)
