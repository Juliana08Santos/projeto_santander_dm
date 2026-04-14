-- Script de inicialização do PostgreSQL + TimescaleDB
-- Executado automaticamente na primeira vez que o container sobe

-- Garantir que o usuário admin existe e tem a senha correta
DO $$ 
BEGIN
    -- Resetar senha do usuário admin (criado via POSTGRES_USER no docker-compose)
    EXECUTE 'ALTER USER admin WITH PASSWORD ''admin123''';
    RAISE NOTICE 'User admin password configured successfully!';
EXCEPTION
    WHEN OTHERS THEN
        RAISE NOTICE 'User admin already configured';
END $$;

-- Habilitar extensão TimescaleDB
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Criar tabela de preços de ações (time-series)
CREATE TABLE IF NOT EXISTS stock_prices (
    ticker VARCHAR(10) NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,
    price DECIMAL(12,2) NOT NULL,
    open DECIMAL(12,2),
    high DECIMAL(12,2),
    low DECIMAL(12,2),
    volume BIGINT,
    market_cap BIGINT,
    company_name VARCHAR(255),
    is_anomaly BOOLEAN DEFAULT FALSE,
    change_pct DECIMAL(8,4),
    kafka_partition INT,
    kafka_offset BIGINT,
    consumed_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (ticker, timestamp)
);

-- Converter para hypertable (otimizado para time-series)
SELECT create_hypertable('stock_prices', 'timestamp', if_not_exists => TRUE);

-- Criar índices para queries comuns
CREATE INDEX IF NOT EXISTS idx_stock_prices_ticker ON stock_prices(ticker);
CREATE INDEX IF NOT EXISTS idx_stock_prices_timestamp ON stock_prices(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_stock_prices_anomaly ON stock_prices(is_anomaly) WHERE is_anomaly = TRUE;

-- Criar tabela agregada (camada Gold - já calculado)
CREATE TABLE IF NOT EXISTS stock_summary (
    ticker VARCHAR(10) NOT NULL,
    date DATE NOT NULL,
    price_min DECIMAL(12,2),
    price_max DECIMAL(12,2),
    price_avg DECIMAL(12,2),
    price_open DECIMAL(12,2),
    price_close DECIMAL(12,2),
    volume_total BIGINT,
    anomalies_count INT,
    records_count INT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (ticker, date)
);

-- Criar view materializada para dashboard (atualização rápida)
CREATE MATERIALIZED VIEW IF NOT EXISTS stock_latest AS
SELECT DISTINCT ON (ticker)
    ticker,
    timestamp,
    price,
    volume,
    market_cap,
    company_name,
    is_anomaly,
    change_pct
FROM stock_prices
ORDER BY ticker, timestamp DESC;

-- Índice na view materializada
CREATE UNIQUE INDEX IF NOT EXISTS idx_stock_latest_ticker ON stock_latest(ticker);

-- Política de retenção: manter dados brutos por 90 dias
SELECT add_retention_policy('stock_prices', INTERVAL '90 days', if_not_exists => TRUE);

-- Grants
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO admin;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO admin;

-- Log de setup concluído
DO $$ 
BEGIN 
    RAISE NOTICE 'Database initialized successfully!';
    RAISE NOTICE 'TimescaleDB version: %', (SELECT extversion FROM pg_extension WHERE extname = 'timescaledb');
END $$;
