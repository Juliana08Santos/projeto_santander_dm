#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Teste End-to-End Completo
Valida todo o fluxo do pipeline desde extração até visualização
"""

import sys
import os
import time
import json
from datetime import datetime, timedelta
from typing import Dict, List
import io

# Configurar encoding UTF-8 para Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.produtor_kafka import StockDataProducer
from kafka import KafkaConsumer
import psycopg2
import pandas as pd


class TesteEndToEnd:
    """Executa teste completo do pipeline"""
    
    def __init__(self):
        self.resultados = {}
        self.tempo_inicio = time.time()
    
    def etapa(self, nome: str):
        """Decorator para marcar etapas do teste"""
        print(f"\n> {nome}...")
    
    def validar_etapa(self, nome: str, sucesso: bool, detalhes: Dict = None):
        """Valida resultado de uma etapa"""
        self.resultados[nome] = {
            'sucesso': sucesso,
            'tempo': time.time() - self.tempo_inicio,
            'detalhes': detalhes or {}
        }
        
        if sucesso:
            print(f"  [OK] {nome} concluído")
        else:
            print(f"  [ERRO] {nome} falhou")
            print(f"    Detalhes: {detalhes}")
    
    def teste_1_producao_dados(self) -> bool:
        """Teste 1: Produção de dados no Kafka"""
        self.etapa("Teste 1: Produção de dados no Kafka")
        
        try:
            from src.produtor_kafka import StockDataProducer
            
            # Inicializar producer
            produtor = StockDataProducer(
                tickers=['PETR4.SA', 'VALE3.SA'],
                servidores_kafka='localhost:9092'
            )
            
            # Enviar 10 mensagens
            mensagens_enviadas = 0
            for _ in range(10):
                produtor.produce_once()
                mensagens_enviadas += 1
                time.sleep(0.1)
            
            self.validar_etapa('producao_kafka', True, {
                'mensagens_enviadas': mensagens_enviadas
            })
            return True
            
        except Exception as e:
            self.validar_etapa('producao_kafka', False, {'erro': str(e)})
            return False
    
    def teste_2_consumo_dados(self) -> bool:
        """Teste 2: Consumo de dados do Kafka"""
        self.etapa("Teste 2: Consumo de dados do Kafka")
        
        try:
            consumidor = KafkaConsumer(
                'stock-prices',
                bootstrap_servers='localhost:9092',
                auto_offset_reset='earliest',
                consumer_timeout_ms=10000,
                value_deserializer=lambda m: json.loads(m.decode('utf-8'))
            )
            
            mensagens_consumidas = 0
            for mensagem in consumidor:
                mensagens_consumidas += 1
                if mensagens_consumidas >= 5:
                    break
            
            consumidor.close()
            
            sucesso = mensagens_consumidas > 0
            self.validar_etapa('consumo_kafka', sucesso, {
                'mensagens_consumidas': mensagens_consumidas
            })
            return sucesso
            
        except Exception as e:
            self.validar_etapa('consumo_kafka', False, {'erro': str(e)})
            return False
    
    def teste_3_persistencia_postgres(self) -> bool:
        """Teste 3: Persistência no PostgreSQL"""
        self.etapa("Teste 3: Persistência no PostgreSQL")
        
        try:
            from dotenv import load_dotenv
            load_dotenv()
            
            conn = psycopg2.connect(
                host=os.getenv('POSTGRES_HOST', 'localhost'),
                port=int(os.getenv('POSTGRES_PORT', 5432)),
                database=os.getenv('POSTGRES_DB', 'santander_stocks'),
                user=os.getenv('POSTGRES_USER', 'postgres'),
                password=os.getenv('POSTGRES_PASSWORD', 'postgres')
            )
            cursor = conn.cursor()
            
            # Inserir dado de teste na tabela acoes_dados
            cursor.execute("""
                INSERT INTO acoes_dados
                    (ticker, data_hora, preco_abertura, preco_fechamento, 
                     preco_maximo, preco_minimo, volume, origem)
                VALUES 
                    (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                'TESTE_E2E',
                datetime.now(),
                100.00,
                100.50,
                101.00,
                99.50,
                1000000,
                'teste_e2e'
            ))
            
            conn.commit()
            
            # Verificar inserção
            cursor.execute("""
                SELECT COUNT(*) FROM acoes_dados
                WHERE ticker = 'TESTE_E2E' AND origem = 'teste_e2e'
            """)
            
            count = cursor.fetchone()[0]
            
            # Limpar dados de teste
            cursor.execute("""
                DELETE FROM acoes_dados
                WHERE ticker = 'TESTE_E2E' AND origem = 'teste_e2e'
            """)
            conn.commit()
            
            cursor.close()
            conn.close()
            
            sucesso = count > 0
            self.validar_etapa('persistencia_postgres', sucesso, {
                'registros_inseridos': count
            })
            return sucesso
            
        except Exception as e:
            self.validar_etapa('persistencia_postgres', False, {'erro': str(e)})
            return False
    
    def teste_4_latencia_e2e(self) -> bool:
        """Teste 4: Latência end-to-end"""
        self.etapa("Teste 4: Latencia end-to-end (Producer > Kafka > Consumer)")
        
        try:
            latencias = []
            
            from src.produtor_kafka import StockDataProducer
            
            for i in range(5):
                inicio = time.time()
                
                # Produzir
                produtor = StockDataProducer(
                    tickers=['PETR4.SA'],
                    servidores_kafka='localhost:9092'
                )
                produtor.produce_once()
                
                # Consumir
                consumidor = KafkaConsumer(
                    'stock-prices',
                    bootstrap_servers='localhost:9092',
                    auto_offset_reset='latest',
                    consumer_timeout_ms=5000
                )
                
                for msg in consumidor:
                    break
                
                fim = time.time()
                latencia = (fim - inicio) * 1000  # ms
                latencias.append(latencia)
                
                consumidor.close()
            
            latencia_media = sum(latencias) / len(latencias)
            latencia_max = max(latencias)
            
            # Considera sucesso se latência média < 5s
            sucesso = latencia_media < 5000
            
            self.validar_etapa('latencia_e2e', sucesso, {
                'latencia_media_ms': round(latencia_media, 2),
                'latencia_max_ms': round(latencia_max, 2),
                'amostras': len(latencias)
            })
            return sucesso
            
        except Exception as e:
            self.validar_etapa('latencia_e2e', False, {'erro': str(e)})
            return False
    
    def teste_5_volume_dados(self) -> bool:
        """Teste 5: Teste de volume (100 mensagens)"""
        self.etapa("Teste 5: Teste de volume (100 mensagens)")
        
        try:
            produtor = StockDataProducer(
                tickers=['PETR4.SA', 'VALE3.SA', 'ITUB4.SA'],
                kafka_bootstrap_servers='localhost:9092'
            )
            
            inicio = time.time()
            mensagens_enviadas = 0
            
            for _ in range(100):
                produtor.produce_once()
                mensagens_enviadas += 1
            
            fim = time.time()
            duracao = fim - inicio
            taxa = mensagens_enviadas / duracao
            
            # Considera sucesso se taxa > 10 msgs/sec
            sucesso = taxa > 10
            
            self.validar_etapa('teste_volume', sucesso, {
                'mensagens_enviadas': mensagens_enviadas,
                'duracao_segundos': round(duracao, 2),
                'taxa_msgs_por_segundo': round(taxa, 2)
            })
            return sucesso
            
        except Exception as e:
            self.validar_etapa('teste_volume', False, {'erro': str(e)})
            return False
    
    def executar_teste_completo(self) -> Dict:
        """Executa bateria completa de testes"""
        print("\n" + "="*60)
        print("TESTE END-TO-END - Pipeline Santander")
        print("="*60)
        
        # Executar testes em sequência
        testes = [
            self.teste_1_producao_dados,
            self.teste_2_consumo_dados,
            self.teste_3_persistencia_postgres,
            self.teste_4_latencia_e2e,
            self.teste_5_volume_dados
        ]
        
        for teste in testes:
            if not teste():
                print(f"\n[AVISO] Teste {teste.__name__} falhou, parando execucao")
                break
            time.sleep(1)
        
        # Resumo
        print("\n" + "="*60)
        print("RESUMO DOS TESTES")
        print("="*60)
        
        total = len(self.resultados)
        passou = sum(1 for r in self.resultados.values() if r['sucesso'])
        
        print(f"\nTotal de testes: {total}")
        print(f"Passou: {passou}")
        print(f"Falhou: {total - passou}")
        
        for nome, resultado in self.resultados.items():
            status = "[OK]" if resultado['sucesso'] else "[ERRO]"
            print(f"\n{status} {nome}:")
            for k, v in resultado['detalhes'].items():
                print(f"    {k}: {v}")
        
        tempo_total = time.time() - self.tempo_inicio
        print(f"\nTempo total: {tempo_total:.2f}s")
        
        if passou == total:
            print("\n[OK] Todos os testes passaram! Pipeline funcionando corretamente.")
            return {'status': 'ok', 'resultados': self.resultados}
        else:
            print("\n[ERRO] Alguns testes falharam. Verifique os erros acima.")
            return {'status': 'erro', 'resultados': self.resultados}


def main():
    """Função principal"""
    teste = TesteEndToEnd()
    resultado = teste.executar_teste_completo()
    
    # Salvar relatório
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    relatorio_path = f"data/quality/reports/e2e_test_{timestamp}.json"
    
    os.makedirs(os.path.dirname(relatorio_path), exist_ok=True)
    
    with open(relatorio_path, 'w') as f:
        json.dump(resultado, f, indent=2, default=str)
    
    print(f"\nRelatório salvo em: {relatorio_path}")
    
    sys.exit(0 if resultado['status'] == 'ok' else 1)


if __name__ == '__main__':
    main()
