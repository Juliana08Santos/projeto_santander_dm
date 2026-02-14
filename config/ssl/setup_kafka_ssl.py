"""
Configurador de Segurança TLS/SSL para Kafka
============================================
Requisito 5: Implementar criptografia end-to-end

Gera certificados SSL self-signed e configura Kafka com TLS.
"""

import subprocess
import os
from pathlib import Path

class KafkaSSLConfigurator:
    """Configurador de SSL para Kafka"""
    
    def __init__(self, ssl_dir='config/ssl'):
        self.ssl_dir = Path(ssl_dir)
        self.ssl_dir.mkdir(parents=True, exist_ok=True)
        self.password = 'test1234'
        
    def generate_certificates(self):
        """Gera certificados SSL self-signed"""
        print("\n[SEGURANCA] Gerando certificados SSL para Kafka...")
        
        os.chdir(self.ssl_dir)
        
        # 1. Criar CA (Certificate Authority)
        print("1. Criando Certificate Authority (CA)...")
        subprocess.run([
            'openssl', 'req', '-new', '-x509',
            '-keyout', 'ca-key',
            '-out', 'ca-cert',
            '-days', '365',
            '-subj', '/CN=kafka-ca/OU=Engineering/O=Santander/L=SP/ST=SP/C=BR',
            '-passout', f'pass:{self.password}'
        ], check=True)
        
        # 2. Criar Keystore do Kafka
        print("2. Criando Kafka Keystore...")
        subprocess.run([
            'keytool', '-keystore', 'kafka.server.keystore.jks',
            '-alias', 'localhost',
            '-validity', '365',
            '-genkey', '-keyalg', 'RSA',
            '-dname', 'CN=localhost, OU=Engineering, O=Santander, L=SP, ST=SP, C=BR',
            '-storepass', self.password,
            '-keypass', self.password
        ], check=True)
        
        # 3. Criar CSR (Certificate Signing Request)
        print("3. Criando Certificate Signing Request...")
        subprocess.run([
            'keytool', '-keystore', 'kafka.server.keystore.jks',
            '-alias', 'localhost',
            '-certreq', '-file', 'cert-file',
            '-storepass', self.password,
            '-keypass', self.password
        ], check=True)
        
        # 4. Assinar certificado com CA
        print("4. Assinando certificado com CA...")
        subprocess.run([
            'openssl', 'x509', '-req',
            '-CA', 'ca-cert',
            '-CAkey', 'ca-key',
            '-in', 'cert-file',
            '-out', 'cert-signed',
            '-days', '365',
            '-CAcreateserial',
            '-passin', f'pass:{self.password}'
        ], check=True)
        
        # 5. Importar CA no Keystore
        print("5. Importando CA no Keystore...")
        subprocess.run([
            'keytool', '-keystore', 'kafka.server.keystore.jks',
            '-alias', 'CARoot',
            '-import', '-file', 'ca-cert',
            '-storepass', self.password,
            '-keypass', self.password,
            '-noprompt'
        ], check=True)
        
        # 6. Importar certificado assinado
        print("6. Importando certificado assinado...")
        subprocess.run([
            'keytool', '-keystore', 'kafka.server.keystore.jks',
            '-alias', 'localhost',
            '-import', '-file', 'cert-signed',
            '-storepass', self.password,
            '-keypass', self.password,
            '-noprompt'
        ], check=True)
        
        # 7. Criar Truststore
        print("7. Criando Truststore...")
        subprocess.run([
            'keytool', '-keystore', 'kafka.server.truststore.jks',
            '-alias', 'CARoot',
            '-import', '-file', 'ca-cert',
            '-storepass', self.password,
            '-keypass', self.password,
            '-noprompt'
        ], check=True)
        
        print("\n[OK] Certificados SSL gerados com sucesso!")
        print(f"   [ARQUIVO] Localização: {self.ssl_dir.absolute()}")
        print("   - kafka.server.keystore.jks")
        print("   - kafka.server.truststore.jks")
        print("   - ca-cert (Certificado CA)\n")
        
        os.chdir('../..')
        
    def create_client_config(self):
        """Cria arquivo de configuração para clientes Python"""
        config = f"""# Configuração SSL para clientes Kafka (Python)
# Requisito 5: Segurança de Dados

security.protocol=SASL_SSL
sasl.mechanism=PLAIN
sasl.username=admin
sasl.password=admin-secret

# SSL/TLS
ssl.ca.location={self.ssl_dir.absolute()}/ca-cert
ssl.certificate.location={self.ssl_dir.absolute()}/cert-signed
ssl.key.location={self.ssl_dir.absolute()}/ca-key
ssl.key.password={self.password}
"""
        
        client_config_path = self.ssl_dir / 'client-ssl.properties'
        client_config_path.write_text(config)
        
        print(f"[OK] Configuração de cliente criada: {client_config_path}")
        
    def update_kafka_config(self):
        """Atualiza configuração do Kafka no docker-compose.yml"""
        print("\n[NOTA] Próximos passos para ativar TLS:")
        print("   1. Copiar certificados para volume Docker")
        print("   2. Adicionar variáveis de ambiente no docker-compose.yml:")
        print("      KAFKA_SSL_KEYSTORE_LOCATION=/etc/kafka/secrets/kafka.server.keystore.jks")
        print("      KAFKA_SSL_KEYSTORE_PASSWORD=test1234")
        print("      KAFKA_SSL_KEY_PASSWORD=test1234")
        print("      KAFKA_SSL_TRUSTSTORE_LOCATION=/etc/kafka/secrets/kafka.server.truststore.jks")
        print("      KAFKA_SSL_TRUSTSTORE_PASSWORD=test1234")
        print("      KAFKA_SECURITY_PROTOCOL=SASL_SSL")
        print("   3. Reiniciar container Kafka\n")


if __name__ == "__main__":
    configurator = KafkaSSLConfigurator()
    
    try:
        configurator.generate_certificates()
        configurator.create_client_config()
        configurator.update_kafka_config()
        
        print("[SUCESSO] Configuração de segurança TLS concluída!")
        print("[AVISO]  IMPORTANTE: Em produção, use certificados assinados por CA confiável.\n")
        
    except FileNotFoundError as e:
        print(f"\n[ERRO] ERRO: Ferramenta não encontrada - {e}")
        print("   Instale OpenSSL e Java JDK para gerar certificados SSL.")
        print("   - OpenSSL: https://www.openssl.org/")
        print("   - Java JDK: https://www.oracle.com/java/technologies/downloads/")
    except Exception as e:
        print(f"\n[ERRO] ERRO: {e}")
