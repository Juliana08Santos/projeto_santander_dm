-- ============================================================================
-- ClickHouse OLAP Data Warehouse - Schema Initialization
-- ============================================================================
--
-- Database: santander_dw
-- Schema Type: Star Schema
-- Fact Table: stock_prices_fact
-- Dimensions: ticker_dim, time_dim, market_dim
-- Materialized Views: daily_stats_mv, monthly_stats_mv, ticker_performance_mv
--
-- Performance:
-- - Partitioned by month (toYYYYMM(date))
-- - Compressed (~10x better than PostgreSQL)
-- - Optimized for aggregations (GROUP BY, AVG, SUM)
--
-- ============================================================================

-- Create database if not exists
CREATE DATABASE IF NOT EXISTS santander_dw;

USE santander_dw;

-- ============================================================================
-- DIMENSION TABLES
-- ============================================================================

-- Dimension: Ticker (stocks)
CREATE TABLE IF NOT EXISTS ticker_dim
(
    ticker_id UInt32,
    ticker_symbol String,
    company_name String,
    ticker_type Enum8('STOCK' = 1, 'ETF' = 2, 'INDEX' = 3),
    sector String,
    country String,
    exchange String,
    created_at DateTime DEFAULT now(),
    updated_at DateTime DEFAULT now()
)
ENGINE = MergeTree()
ORDER BY (ticker_id)
SETTINGS index_granularity = 8192;

-- Dimension: Time (date hierarchy)
CREATE TABLE IF NOT EXISTS time_dim
(
    date_id Date,
    year UInt16,
    quarter UInt8,
    month UInt8,
    week_of_year UInt8,
    day_of_month UInt8,
    day_of_week UInt8,
    day_name Enum8('Monday' = 1, 'Tuesday' = 2, 'Wednesday' = 3, 'Thursday' = 4, 'Friday' = 5, 'Saturday' = 6, 'Sunday' = 7),
    is_weekend UInt8,
    is_holiday UInt8,
    fiscal_year UInt16,
    fiscal_quarter UInt8
)
ENGINE = MergeTree()
ORDER BY (date_id)
SETTINGS index_granularity = 8192;

-- Dimension: Market
CREATE TABLE IF NOT EXISTS market_dim
(
    market_id UInt16,
    market_name String,
    market_code String,
    country String,
    currency String,
    timezone String,
    trading_hours_start Time,
    trading_hours_end Time,
    created_at DateTime DEFAULT now()
)
ENGINE = MergeTree()
ORDER BY (market_id)
SETTINGS index_granularity = 8192;

-- ============================================================================
-- FACT TABLE
-- ============================================================================

-- Fact Table: Stock Prices (central fact table)
CREATE TABLE IF NOT EXISTS stock_prices_fact
(
    date Date,
    timestamp DateTime,
    ticker_id UInt32,
    market_id UInt16,
    
    -- Price data
    open Decimal(18, 4),
    high Decimal(18, 4),
    low Decimal(18, 4),
    close Decimal(18, 4),
    adjusted_close Decimal(18, 4),
    
    -- Volume data
    volume UInt64,
    volume_usd Decimal(18, 2),
    
    -- Calculated metrics (pre-computed for performance)
    daily_return Decimal(10, 6),  -- (close - prev_close) / prev_close
    intraday_range Decimal(18, 4),  -- high - low
    price_change Decimal(18, 4),  -- close - open
    price_change_pct Decimal(10, 4),  -- (close - open) / open * 100
    
    -- Volatility indicators
    volatility_5d Decimal(10, 6),  -- 5-day rolling volatility
    volatility_20d Decimal(10, 6),  -- 20-day rolling volatility
    
    -- Moving averages
    sma_10 Decimal(18, 4),  -- Simple Moving Average 10 days
    sma_20 Decimal(18, 4),  -- Simple Moving Average 20 days
    sma_50 Decimal(18, 4),  -- Simple Moving Average 50 days
    
    -- Metadata
    data_source String,
    inserted_at DateTime DEFAULT now()
)
ENGINE = MergeTree()
PARTITION BY toYYYYMM(date)  -- Partition by month for efficient queries
ORDER BY (ticker_id, date, timestamp)
SETTINGS index_granularity = 8192;

-- ============================================================================
-- MATERIALIZED VIEWS (Pre-computed aggregations)
-- ============================================================================

-- Materialized View: Daily Statistics by Ticker
CREATE MATERIALIZED VIEW IF NOT EXISTS daily_stats_mv
ENGINE = AggregatingMergeTree()
PARTITION BY toYYYYMM(date)
ORDER BY (ticker_id, date)
SETTINGS index_granularity = 8192
AS
SELECT
    date,
    ticker_id,
    
    -- Aggregations
    avgState(close) AS avg_close,
    sumState(volume) AS total_volume,
    sumState(volume_usd) AS total_volume_usd,
    maxState(high) AS max_high,
    minState(low) AS min_low,
    
    -- Price statistics
    avgState(daily_return) AS avg_return,
    stddevPopState(daily_return) AS volatility,
    
    -- Count
    countState() AS trade_count
FROM stock_prices_fact
GROUP BY date, ticker_id;

-- Materialized View: Monthly Statistics by Ticker
CREATE MATERIALIZED VIEW IF NOT EXISTS monthly_stats_mv
ENGINE = AggregatingMergeTree()
PARTITION BY toYear(month_start)
ORDER BY (ticker_id, month_start)
SETTINGS index_granularity = 8192
AS
SELECT
    toStartOfMonth(date) AS month_start,
    ticker_id,
    
    -- Monthly aggregations
    avgState(close) AS avg_close,
    sumState(volume) AS total_volume,
    maxState(high) AS max_high,
    minState(low) AS min_low,
    
    -- Performance metrics
    avgState(daily_return) AS avg_monthly_return,
    stddevPopState(daily_return) AS monthly_volatility,
    
    -- Count
    countState() AS trading_days
FROM stock_prices_fact
GROUP BY toStartOfMonth(date), ticker_id;

-- Materialized View: Ticker Performance Summary
CREATE MATERIALIZED VIEW IF NOT EXISTS ticker_performance_mv
ENGINE = AggregatingMergeTree()
ORDER BY (ticker_id)
SETTINGS index_granularity = 8192
AS
SELECT
    ticker_id,
    
    -- Historical statistics
    minState(date) AS first_trade_date,
    maxState(date) AS last_trade_date,
    countState() AS total_records,
    
    -- Price extremes
    maxState(high) AS all_time_high,
    minState(low) AS all_time_low,
    avgState(close) AS avg_price,
    
    -- Volume statistics
    sumState(volume) AS total_volume,
    avgState(volume) AS avg_volume,
    maxState(volume) AS max_volume,
    
    -- Performance metrics
    avgState(daily_return) AS avg_return,
    stddevPopState(daily_return) AS volatility
FROM stock_prices_fact
GROUP BY ticker_id;

-- ============================================================================
-- SEED DATA - Dimensions
-- ============================================================================

-- Seed: Tickers
INSERT INTO ticker_dim (ticker_id, ticker_symbol, company_name, ticker_type, sector, country, exchange) VALUES
(1, 'PETR4.SA', 'Petrobras PN', 'STOCK', 'Energy', 'Brazil', 'BOVESPA'),
(2, 'VALE3.SA', 'Vale ON', 'STOCK', 'Materials', 'Brazil', 'BOVESPA'),
(3, 'ITUB4.SA', 'Itaú Unibanco PN', 'STOCK', 'Financials', 'Brazil', 'BOVESPA'),
(4, 'BBDC4.SA', 'Bradesco PN', 'STOCK', 'Financials', 'Brazil', 'BOVESPA'),
(5, 'ABEV3.SA', 'Ambev ON', 'STOCK', 'Consumer Staples', 'Brazil', 'BOVESPA');

-- Seed: Markets
INSERT INTO market_dim (market_id, market_name, market_code, country, currency, timezone, trading_hours_start, trading_hours_end) VALUES
(1, 'B3 - Brasil Bolsa Balcão', 'BOVESPA', 'Brazil', 'BRL', 'America/Sao_Paulo', '10:00:00', '17:00:00'),
(2, 'New York Stock Exchange', 'NYSE', 'United States', 'USD', 'America/New_York', '09:30:00', '16:00:00'),
(3, 'NASDAQ', 'NASDAQ', 'United States', 'USD', 'America/New_York', '09:30:00', '16:00:00');

-- Seed: Time dimension (populate for current year + 2 years)
INSERT INTO time_dim (date_id, year, quarter, month, week_of_year, day_of_month, day_of_week, day_name, is_weekend, is_holiday, fiscal_year, fiscal_quarter)
SELECT
    date_id,
    toYear(date_id) AS year,
    toQuarter(date_id) AS quarter,
    toMonth(date_id) AS month,
    toWeek(date_id) AS week_of_year,
    toDayOfMonth(date_id) AS day_of_month,
    toDayOfWeek(date_id) AS day_of_week,
    CASE toDayOfWeek(date_id)
        WHEN 1 THEN 'Monday'
        WHEN 2 THEN 'Tuesday'
        WHEN 3 THEN 'Wednesday'
        WHEN 4 THEN 'Thursday'
        WHEN 5 THEN 'Friday'
        WHEN 6 THEN 'Saturday'
        WHEN 7 THEN 'Sunday'
    END AS day_name,
    CASE WHEN toDayOfWeek(date_id) IN (6, 7) THEN 1 ELSE 0 END AS is_weekend,
    0 AS is_holiday,  -- TODO: Implement holiday calendar
    toYear(date_id) AS fiscal_year,
    toQuarter(date_id) AS fiscal_quarter
FROM
(
    SELECT toDate('2024-01-01') + number AS date_id
    FROM numbers(1095)  -- 3 years (2024-2026)
);

-- ============================================================================
-- INDEXES AND OPTIMIZATIONS
-- ============================================================================

-- Skip index for faster date range queries
ALTER TABLE stock_prices_fact ADD INDEX idx_date_minmax date TYPE minmax GRANULARITY 3;

-- Skip index for ticker filtering
ALTER TABLE stock_prices_fact ADD INDEX idx_ticker_set ticker_id TYPE set(100) GRANULARITY 4;

-- ============================================================================
-- HELPER VIEWS (for easier querying)
-- ============================================================================

-- View: Latest prices by ticker
CREATE VIEW IF NOT EXISTS v_latest_prices AS
SELECT
    f.ticker_id,
    t.ticker_symbol,
    t.company_name,
    f.date,
    f.close,
    f.volume,
    f.daily_return,
    f.volatility_20d
FROM stock_prices_fact f
INNER JOIN ticker_dim t ON f.ticker_id = t.ticker_id
INNER JOIN (
    SELECT ticker_id, max(date) AS max_date
    FROM stock_prices_fact
    GROUP BY ticker_id
) latest ON f.ticker_id = latest.ticker_id AND f.date = latest.max_date
ORDER BY t.ticker_symbol;

-- View: Daily stats merged (query materialized view)
CREATE VIEW IF NOT EXISTS v_daily_stats AS
SELECT
    d.date,
    t.ticker_symbol,
    t.company_name,
    avgMerge(d.avg_close) AS avg_close,
    sumMerge(d.total_volume) AS total_volume,
    maxMerge(d.max_high) AS max_high,
    minMerge(d.min_low) AS min_low,
    avgMerge(d.avg_return) AS avg_return,
    stddevPopMerge(d.volatility) AS volatility,
    countMerge(d.trade_count) AS trade_count
FROM daily_stats_mv d
INNER JOIN ticker_dim t ON d.ticker_id = t.ticker_id
GROUP BY d.date, t.ticker_symbol, t.company_name
ORDER BY d.date DESC, t.ticker_symbol;

-- ============================================================================
-- SAMPLE QUERIES (for testing performance)
-- ============================================================================

-- Query 1: Average close price by ticker (last 30 days)
-- SELECT
--     t.ticker_symbol,
--     avg(f.close) AS avg_close,
--     sum(f.volume) AS total_volume
-- FROM stock_prices_fact f
-- INNER JOIN ticker_dim t ON f.ticker_id = t.ticker_id
-- WHERE f.date >= today() - INTERVAL 30 DAY
-- GROUP BY t.ticker_symbol
-- ORDER BY total_volume DESC;

-- Query 2: Monthly performance (using materialized view)
-- SELECT
--     month_start,
--     ticker_id,
--     avgMerge(avg_close) AS avg_close,
--     avgMerge(avg_monthly_return) * 100 AS return_pct,
--     stddevPopMerge(monthly_volatility) * 100 AS volatility_pct
-- FROM monthly_stats_mv
-- WHERE month_start >= '2025-01-01'
-- GROUP BY month_start, ticker_id
-- ORDER BY month_start DESC, ticker_id;

-- Query 3: Top 10 most volatile tickers
-- SELECT
--     ticker_id,
--     stddevPopMerge(volatility) AS total_volatility
-- FROM ticker_performance_mv
-- GROUP BY ticker_id
-- ORDER BY total_volatility DESC
-- LIMIT 10;

-- ============================================================================
-- GRANTS (Security)
-- ============================================================================

-- Grant SELECT permission to analyst role
-- CREATE ROLE IF NOT EXISTS analyst;
-- GRANT SELECT ON santander_dw.* TO analyst;

-- ============================================================================
-- END OF SCHEMA
-- ============================================================================

SELECT 'ClickHouse OLAP Data Warehouse initialized successfully!' AS status;
