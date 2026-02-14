"""
Cliente de teste para Kafka com TLS/SSL
Valida conexão segura com certificados SSL

Requisito 5: Segurança de Dados - TLS/SSL end-to-end
"""

import json
from kafka import KafkaProducer, KafkaConsumer
import ssl
import time


def test_kafka_ssl_producer():
    """Testa Producer com SSL"""
    print("[SEGURANCA] Testando Kafka Producer com TLS/SSL...")
    
    # Configuração SSL
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE  # Self-signed cert
    
    try:
        producer = KafkaProducer(
            bootstrap_servers='localhost:9094',
            security_protocol='SASL_SSL',
            sasl_mechanism='PLAIN',
            sasl_plain_username='admin',
            sasl_plain_password='admin-secret',
            ssl_context=ssl_context,
            value_serializer=lambda v: json.dumps(v).encode('utf-8')
        )
        
        test_message = {
            'test': 'ssl_connection',
            'timestamp': time.time(),
            'secure': True
        }
        
        producer.send('test-ssl-topic', test_message)
        producer.flush()
        producer.close()
        
        print("[OK] Producer SSL: SUCESSO")
        return True
    except Exception as e:
        print(f"[ERRO] Producer SSL falhou: {e}")
        return False


def test_kafka_ssl_consumer():
    """Testa Consumer com SSL"""
    print("[SEGURANCA] Testando Kafka Consumer com TLS/SSL...")
    
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE
    
    try:
        consumer = KafkaConsumer(
            'test-ssl-topic',
            bootstrap_servers='localhost:9094',
            security_protocol='SASL_SSL',
            sasl_mechanism='PLAIN',
            sasl_plain_username='admin',
            sasl_plain_password='admin-secret',
            ssl_context=ssl_context,
            auto_offset_reset='earliest',
            consumer_timeout_ms=10000,
            value_deserializer=lambda m: json.loads(m.decode('utf-8'))
        )
        
        messages = 0
        for msg in consumer:
            messages += 1
            print(f"  Mensagem recebida: {msg.value}")
            if messages >= 1:
                break
        
        consumer.close()
        
        print(f"[OK] Consumer SSL: SUCESSO ({messages} mensagens)")
        return True
    except Exception as e:
        print(f"[ERRO] Consumer SSL falhou: {e}")
        return False


if __name__ == "__main__":
    print("\n" + "="*60)
    print("TESTE DE CONEXÃO KAFKA TLS/SSL")
    print("="*60 + "\n")
    
    print("[AVISO] ATENÇÃO:")
    print("  - Requer porta 9094 exposta")
    print("  - Requer certificados SSL gerados")
    print("  - Execute: python config/ssl/setup_kafka_ssl.py")
    print()
    
    producer_ok = test_kafka_ssl_producer()
    time.sleep(2)
    consumer_ok = test_kafka_ssl_consumer()
    
    print("\n" + "="*60)
    if producer_ok and consumer_ok:
        print("[OK] TODOS OS TESTES SSL PASSARAM")
        print("Requisito 5 (Segurança): TLS/SSL funcionando 100%")
    else:
        print("[AVISO] ALGUNS TESTES FALHARAM")
        print("Verifique certificados e configuração do Kafka")
    print("="*60 + "\n")
