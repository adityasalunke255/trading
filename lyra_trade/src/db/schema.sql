-- LyraTrade Mentor Database Schema

-- Candles table: stores OHLCV data
CREATE TABLE IF NOT EXISTS candles (
    symbol TEXT NOT NULL,
    ts TIMESTAMP NOT NULL,
    interval TEXT NOT NULL,
    open DOUBLE,
    high DOUBLE,
    low DOUBLE,
    close DOUBLE,
    volume DOUBLE,
    PRIMARY KEY (symbol, ts, interval)
);

CREATE INDEX IF NOT EXISTS idx_candles_symbol_ts ON candles(symbol, ts);
CREATE INDEX IF NOT EXISTS idx_candles_ts ON candles(ts);

-- Features table: stores computed technical indicators
CREATE TABLE IF NOT EXISTS features (
    symbol TEXT NOT NULL,
    ts TIMESTAMP NOT NULL,
    interval TEXT NOT NULL,
    ema8 DOUBLE,
    ema21 DOUBLE,
    ema50 DOUBLE,
    rsi14 DOUBLE,
    atr14 DOUBLE,
    vwap DOUBLE,
    donchian_high DOUBLE,
    donchian_low DOUBLE,
    macd DOUBLE,
    macd_signal DOUBLE,
    macd_hist DOUBLE,
    bollinger_upper DOUBLE,
    bollinger_middle DOUBLE,
    bollinger_lower DOUBLE,
    PRIMARY KEY (symbol, ts, interval)
);

CREATE INDEX IF NOT EXISTS idx_features_symbol_ts ON features(symbol, ts);

-- Strategies table: stores strategy metadata
CREATE TABLE IF NOT EXISTS strategies (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    strategy_type TEXT,
    params TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    version INTEGER DEFAULT 1,
    status TEXT DEFAULT 'active'
);

-- Backtests table: stores backtest results
CREATE TABLE IF NOT EXISTS backtests (
    id TEXT PRIMARY KEY,
    strategy_id TEXT NOT NULL,
    symbol TEXT NOT NULL,
    start_date TIMESTAMP NOT NULL,
    end_date TIMESTAMP NOT NULL,
    initial_capital DOUBLE,
    params TEXT,
    metrics TEXT,
    trades TEXT,
    equity_curve TEXT,
    run_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (strategy_id) REFERENCES strategies(id)
);

CREATE INDEX IF NOT EXISTS idx_backtests_strategy ON backtests(strategy_id);
CREATE INDEX IF NOT EXISTS idx_backtests_symbol ON backtests(symbol);

-- Audit logs table: immutable event log
CREATE TABLE IF NOT EXISTS audit_logs (
    id TEXT PRIMARY KEY,
    event_type TEXT NOT NULL,
    payload TEXT,
    ts TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_audit_logs_ts ON audit_logs(ts);
CREATE INDEX IF NOT EXISTS idx_audit_logs_event_type ON audit_logs(event_type);