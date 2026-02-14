#!/bin/bash

###############################################################################
# Kafka SSL/TLS Certificates Generation Script
###############################################################################
# Purpose: Generate SSL certificates for Kafka SASL/SSL security
# Requirements: openssl, keytool (Java JDK)
# Usage: bash scripts/setup/03_generate_kafka_certs.sh
###############################################################################

set -e  # Exit on error

# Color output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Configuration
CERTS_DIR="configs/kafka/secrets"
CA_PASSWORD="santander-ca-password"
KEYSTORE_PASSWORD="santander-keystore-pass"
TRUSTSTORE_PASSWORD="santander-truststore-pass"
VALIDITY_DAYS=3650  # 10 years
KEYSIZE=4096

###############################################################################
# Utility Functions
###############################################################################

print_header() {
    echo -e "${CYAN}"
    echo "╔════════════════════════════════════════════════════════════════╗"
    echo "║      Kafka SSL/TLS Certificates Generator                     ║"
    echo "║      Academia Santander - Security Implementation             ║"
    echo "╚════════════════════════════════════════════════════════════════╝"
    echo -e "${NC}"
}

print_step() {
    echo -e "${CYAN}[STEP]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[[OK]]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[!]${NC} $1"
}

print_error() {
    echo -e "${RED}[[ERRO]]${NC} $1"
}

check_prerequisites() {
    print_step "Checking prerequisites..."
    
    # Check openssl
    if ! command -v openssl &> /dev/null; then
        print_error "openssl not found. Please install: apt-get install openssl"
        exit 1
    fi
    print_success "openssl found: $(openssl version)"
    
    # Check keytool (Java)
    if ! command -v keytool &> /dev/null; then
        print_error "keytool not found. Please install Java JDK"
        exit 1
    fi
    print_success "keytool found"
    
    # Check for existing certificates
    if [ -d "$CERTS_DIR" ] && [ "$(ls -A $CERTS_DIR 2>/dev/null)" ]; then
        print_warning "Existing certificates found in $CERTS_DIR"
        read -p "Overwrite existing certificates? [y/N]: " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            print_error "Aborted by user"
            exit 1
        fi
        rm -rf "$CERTS_DIR"/*
    fi
}

create_directories() {
    print_step "Creating directories..."
    
    mkdir -p "$CERTS_DIR"
    mkdir -p "$CERTS_DIR/ca"
    mkdir -p "$CERTS_DIR/kafka"
    mkdir -p "$CERTS_DIR/client"
    
    print_success "Directories created: $CERTS_DIR"
}

###############################################################################
# Certificate Authority (CA)
###############################################################################

generate_ca() {
    print_step "Generating Certificate Authority (CA)..."
    
    cd "$CERTS_DIR/ca"
    
    # Generate CA private key
    openssl req -new -x509 \
        -keyout ca-key.pem \
        -out ca-cert.pem \
        -days $VALIDITY_DAYS \
        -passout pass:"$CA_PASSWORD" \
        -subj "/C=BR/ST=SP/L=SaoPaulo/O=AcademiaSantander/OU=DataEngineering/CN=SantanderCA"
    
    print_success "CA certificate generated: ca-cert.pem"
    print_success "CA private key: ca-key.pem"
    
    cd - > /dev/null
}

create_truststore() {
    print_step "Creating truststore (contains CA cert)..."
    
    # Import CA cert into truststore
    keytool -keystore "$CERTS_DIR/kafka.truststore.jks" \
        -alias CARoot \
        -import \
        -file "$CERTS_DIR/ca/ca-cert.pem" \
        -storepass "$TRUSTSTORE_PASSWORD" \
        -noprompt
    
    print_success "Truststore created: kafka.truststore.jks"
}

###############################################################################
# Kafka Broker Certificates
###############################################################################

generate_broker_keystore() {
    print_step "Generating Kafka broker keystore..."
    
    # Generate broker keystore with private key
    keytool -genkey \
        -keystore "$CERTS_DIR/kafka/kafka.keystore.jks" \
        -alias kafka-broker \
        -validity $VALIDITY_DAYS \
        -keyalg RSA \
        -keysize $KEYSIZE \
        -storepass "$KEYSTORE_PASSWORD" \
        -keypass "$KEYSTORE_PASSWORD" \
        -dname "C=BR, ST=SP, L=SaoPaulo, O=AcademiaSantander, OU=DataEngineering, CN=kafka" \
        -ext SAN=DNS:kafka,DNS:localhost,IP:127.0.0.1
    
    print_success "Kafka keystore generated: kafka.keystore.jks"
}

sign_broker_certificate() {
    print_step "Signing Kafka broker certificate with CA..."
    
    cd "$CERTS_DIR/kafka"
    
    # Export certificate signing request (CSR)
    keytool -keystore kafka.keystore.jks \
        -alias kafka-broker \
        -certreq \
        -file kafka-broker.csr \
        -storepass "$KEYSTORE_PASSWORD"
    
    print_success "CSR created: kafka-broker.csr"
    
    # Sign CSR with CA
    openssl x509 -req \
        -CA ../ca/ca-cert.pem \
        -CAkey ../ca/ca-key.pem \
        -in kafka-broker.csr \
        -out kafka-broker-signed.pem \
        -days $VALIDITY_DAYS \
        -CAcreateserial \
        -passin pass:"$CA_PASSWORD" \
        -extensions v3_req \
        -extfile <(cat <<EOF
[v3_req]
subjectAltName = DNS:kafka,DNS:localhost,IP:127.0.0.1
EOF
)
    
    print_success "Broker certificate signed: kafka-broker-signed.pem"
    
    # Import CA cert into broker keystore
    keytool -keystore kafka.keystore.jks \
        -alias CARoot \
        -import \
        -file ../ca/ca-cert.pem \
        -storepass "$KEYSTORE_PASSWORD" \
        -noprompt
    
    print_success "CA cert imported into broker keystore"
    
    # Import signed broker cert into keystore
    keytool -keystore kafka.keystore.jks \
        -alias kafka-broker \
        -import \
        -file kafka-broker-signed.pem \
        -storepass "$KEYSTORE_PASSWORD" \
        -noprompt
    
    print_success "Signed broker cert imported into keystore"
    
    cd - > /dev/null
}

###############################################################################
# Client Certificates
###############################################################################

generate_client_certificates() {
    print_step "Generating client certificates (for producers/consumers)..."
    
    cd "$CERTS_DIR/client"
    
    # Generate client keystore
    keytool -genkey \
        -keystore client.keystore.jks \
        -alias kafka-client \
        -validity $VALIDITY_DAYS \
        -keyalg RSA \
        -keysize $KEYSIZE \
        -storepass "$KEYSTORE_PASSWORD" \
        -keypass "$KEYSTORE_PASSWORD" \
        -dname "C=BR, ST=SP, L=SaoPaulo, O=AcademiaSantander, OU=DataEngineering, CN=kafka-client"
    
    print_success "Client keystore generated: client.keystore.jks"
    
    # Export client CSR
    keytool -keystore client.keystore.jks \
        -alias kafka-client \
        -certreq \
        -file client.csr \
        -storepass "$KEYSTORE_PASSWORD"
    
    # Sign client CSR with CA
    openssl x509 -req \
        -CA ../ca/ca-cert.pem \
        -CAkey ../ca/ca-key.pem \
        -in client.csr \
        -out client-signed.pem \
        -days $VALIDITY_DAYS \
        -CAcreateserial \
        -passin pass:"$CA_PASSWORD"
    
    print_success "Client certificate signed: client-signed.pem"
    
    # Import CA cert into client keystore
    keytool -keystore client.keystore.jks \
        -alias CARoot \
        -import \
        -file ../ca/ca-cert.pem \
        -storepass "$KEYSTORE_PASSWORD" \
        -noprompt
    
    # Import signed client cert
    keytool -keystore client.keystore.jks \
        -alias kafka-client \
        -import \
        -file client-signed.pem \
        -storepass "$KEYSTORE_PASSWORD" \
        -noprompt
    
    print_success "Client certificates configured"
    
    # Create client truststore (copy from main truststore)
    cp ../kafka.truststore.jks client.truststore.jks
    print_success "Client truststore created"
    
    cd - > /dev/null
}

###############################################################################
# Configuration Files
###############################################################################

create_jaas_config() {
    print_step "Creating JAAS configuration..."
    
    cat > "$CERTS_DIR/kafka_server_jaas.conf" <<EOF
KafkaServer {
    org.apache.kafka.common.security.plain.PlainLoginModule required
    username="admin"
    password="admin-secret"
    user_admin="admin-secret"
    user_producer="producer-secret"
    user_consumer="consumer-secret";
};

Client {
    org.apache.kafka.common.security.plain.PlainLoginModule required
    username="admin"
    password="admin-secret";
};
EOF
    
    print_success "JAAS config created: kafka_server_jaas.conf"
}

create_ssl_config() {
    print_step "Creating SSL properties file..."
    
    cat > "$CERTS_DIR/ssl.properties" <<EOF
# Kafka SSL/TLS Configuration
# Generated: $(date)

# Security Protocol
security.protocol=SASL_SSL
sasl.mechanism=PLAIN

# SSL Configuration
ssl.truststore.location=/etc/kafka/secrets/kafka.truststore.jks
ssl.truststore.password=$TRUSTSTORE_PASSWORD
ssl.keystore.location=/etc/kafka/secrets/kafka/kafka.keystore.jks
ssl.keystore.password=$KEYSTORE_PASSWORD
ssl.key.password=$KEYSTORE_PASSWORD

# Client Authentication
sasl.jaas.config=org.apache.kafka.common.security.plain.PlainLoginModule required \
    username="producer" \
    password="producer-secret";
EOF
    
    print_success "SSL properties created: ssl.properties"
}

create_python_config() {
    print_step "Creating Python client configuration..."
    
    cat > "$CERTS_DIR/kafka_python_config.py" <<'EOF'
"""
Kafka Python Client Configuration with SSL/SASL
Usage: 
    from kafka_python_config import get_producer_config, get_consumer_config
"""

import os
from pathlib import Path

CERTS_DIR = Path(__file__).parent

def get_producer_config():
    """Get Kafka Producer SSL/SASL configuration"""
    return {
        'bootstrap_servers': 'localhost:9093',
        'security_protocol': 'SASL_SSL',
        'sasl_mechanism': 'PLAIN',
        'sasl_plain_username': 'producer',
        'sasl_plain_password': 'producer-secret',
        'ssl_check_hostname': False,  # For localhost testing
        'ssl_cafile': str(CERTS_DIR / 'ca' / 'ca-cert.pem'),
        'ssl_certfile': str(CERTS_DIR / 'client' / 'client-signed.pem'),
        'ssl_keyfile': None,  # If you export client key separately
        'value_serializer': lambda v: json.dumps(v).encode('utf-8')
    }

def get_consumer_config():
    """Get Kafka Consumer SSL/SASL configuration"""
    return {
        'bootstrap_servers': 'localhost:9093',
        'security_protocol': 'SASL_SSL',
        'sasl_mechanism': 'PLAIN',
        'sasl_plain_username': 'consumer',
        'sasl_plain_password': 'consumer-secret',
        'ssl_check_hostname': False,
        'ssl_cafile': str(CERTS_DIR / 'ca' / 'ca-cert.pem'),
        'group_id': 'santander-consumer-group',
        'auto_offset_reset': 'earliest',
        'value_deserializer': lambda m: json.loads(m.decode('utf-8'))
    }
EOF
    
    print_success "Python config created: kafka_python_config.py"
}

create_passwords_file() {
    print_step "Saving passwords securely..."
    
    cat > "$CERTS_DIR/passwords.txt" <<EOF
# Kafka SSL/SASL Passwords
# KEEP THIS FILE SECURE! Add to .gitignore

CA Password: $CA_PASSWORD
Keystore Password: $KEYSTORE_PASSWORD
Truststore Password: $TRUSTSTORE_PASSWORD

# SASL Users
Admin: admin / admin-secret
Producer: producer / producer-secret
Consumer: consumer / consumer-secret

# SSL Files Location
CA Cert: $CERTS_DIR/ca/ca-cert.pem
Kafka Keystore: $CERTS_DIR/kafka/kafka.keystore.jks
Truststore: $CERTS_DIR/kafka.truststore.jks
Client Keystore: $CERTS_DIR/client/client.keystore.jks

# Docker Compose Environment Variables
Add to docker-compose.yml under kafka service:

environment:
  KAFKA_SECURITY_PROTOCOL: SASL_SSL
  KAFKA_SASL_MECHANISM: PLAIN
  KAFKA_SSL_KEYSTORE_LOCATION: /etc/kafka/secrets/kafka/kafka.keystore.jks
  KAFKA_SSL_KEYSTORE_PASSWORD: $KEYSTORE_PASSWORD
  KAFKA_SSL_KEY_PASSWORD: $KEYSTORE_PASSWORD
  KAFKA_SSL_TRUSTSTORE_LOCATION: /etc/kafka/secrets/kafka.truststore.jks
  KAFKA_SSL_TRUSTSTORE_PASSWORD: $TRUSTSTORE_PASSWORD
  KAFKA_OPTS: "-Djava.security.auth.login.config=/etc/kafka/secrets/kafka_server_jaas.conf"

volumes:
  - ./configs/kafka/secrets:/etc/kafka/secrets
EOF
    
    chmod 600 "$CERTS_DIR/passwords.txt"  # Secure file permissions
    
    print_success "Passwords saved: passwords.txt (chmod 600)"
}

###############################################################################
# Validation
###############################################################################

verify_certificates() {
    print_step "Verifying certificates..."
    
    echo ""
    echo "CA Certificate Details:"
    openssl x509 -in "$CERTS_DIR/ca/ca-cert.pem" -text -noout | grep -E "Subject:|Issuer:|Not Before|Not After"
    
    echo ""
    echo "Broker Keystore Contents:"
    keytool -list -v -keystore "$CERTS_DIR/kafka/kafka.keystore.jks" -storepass "$KEYSTORE_PASSWORD" | grep -E "Alias name:|Owner:|Issuer:|Valid from"
    
    echo ""
    echo "Truststore Contents:"
    keytool -list -v -keystore "$CERTS_DIR/kafka.truststore.jks" -storepass "$TRUSTSTORE_PASSWORD" | grep -E "Alias name:|Owner:"
    
    print_success "Certificates verified successfully"
}

###############################################################################
# Summary
###############################################################################

print_summary() {
    echo ""
    echo -e "${GREEN}╔════════════════════════════════════════════════════════════════╗"
    echo "║         SSL/TLS Certificates Generated Successfully!          ║"
    echo "╚════════════════════════════════════════════════════════════════╝${NC}"
    echo ""
    echo "[ARQUIVO] Certificates Location: $CERTS_DIR"
    echo ""
    echo "Generated Files:"
    echo "  [OK] CA Certificate: ca/ca-cert.pem"
    echo "  [OK] Kafka Keystore: kafka/kafka.keystore.jks"
    echo "  [OK] Truststore: kafka.truststore.jks"
    echo "  [OK] Client Keystore: client/client.keystore.jks"
    echo "  [OK] JAAS Config: kafka_server_jaas.conf"
    echo "  [OK] SSL Properties: ssl.properties"
    echo "  [OK] Python Config: kafka_python_config.py"
    echo "  [OK] Passwords: passwords.txt"
    echo ""
    echo "Next Steps:"
    echo "  1. Update docker-compose.yml with SSL/SASL settings"
    echo "  2. Mount secrets directory: ./configs/kafka/secrets:/etc/kafka/secrets"
    echo "  3. Update producer/consumer to use SSL config"
    echo "  4. Restart Kafka: docker-compose restart kafka"
    echo "  5. Test connection: kafka-console-producer/consumer with SSL"
    echo ""
    echo "Python Usage:"
    echo "  from configs.kafka.secrets.kafka_python_config import get_producer_config"
    echo "  producer = KafkaProducer(**get_producer_config())"
    echo ""
    echo "Security Notes:"
    echo "  [AVISO]  Add configs/kafka/secrets/*.jks to .gitignore"
    echo "  [AVISO]  Keep passwords.txt secure (chmod 600)"
    echo "  [AVISO]  Never commit private keys to version control"
    echo "  [AVISO]  Use environment variables for passwords in production"
    echo ""
}

###############################################################################
# Main Execution
###############################################################################

main() {
    print_header
    
    check_prerequisites
    create_directories
    
    # Generate CA
    generate_ca
    create_truststore
    
    # Generate Broker Certificates
    generate_broker_keystore
    sign_broker_certificate
    
    # Generate Client Certificates
    generate_client_certificates
    
    # Configuration Files
    create_jaas_config
    create_ssl_config
    create_python_config
    create_passwords_file
    
    # Verification
    verify_certificates
    
    # Summary
    print_summary
    
    echo -e "${GREEN}[[OK]] SSL/TLS certificate generation completed!${NC}"
}

# Run main function
main "$@"
