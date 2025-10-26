"""Database client for LyraTrade Mentor using DuckDB"""
import duckdb
import os
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
import structlog

logger = structlog.get_logger()

class DatabaseClient:
    """DuckDB client for LyraTrade data storage"""
    
    def __init__(self, db_path: str):
        """Initialize database client
        
        Args:
            db_path: Path to DuckDB database file
        """
        self.db_path = db_path
        
        # Create directory if it doesn't exist
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Connect to database
        self.conn = duckdb.connect(db_path)
        
        # Initialize schema
        self._initialize_schema()
        
        logger.info("DatabaseClient initialized", db_path=db_path)
    
    def _initialize_schema(self):
        """Initialize database schema"""
        schema_path = Path(__file__).parent / "schema.sql"
        
        if schema_path.exists():
            with open(schema_path, 'r') as f:
                schema_sql = f.read()
                # Execute each statement separately
                for statement in schema_sql.split(';'):
                    statement = statement.strip()
                    if statement:
                        self.conn.execute(statement)
            logger.info("Database schema initialized")
        else:
            logger.warning("Schema file not found", path=str(schema_path))
    
    def insert_candles(self, candles_df, symbol: str, interval: str = "15m"):
        """Insert candle data into database
        
        Args:
            candles_df: DataFrame with columns [ts, open, high, low, close, volume]
            symbol: Trading symbol
            interval: Timeframe (default: 15m)
        """
        if candles_df.empty:
            logger.warning("Empty candles dataframe", symbol=symbol)
            return
        
        # Prepare data
        df = candles_df.copy()
        df['symbol'] = symbol
        df['interval'] = interval
        
        # Ensure columns are in correct order
        df = df[['symbol', 'ts', 'interval', 'open', 'high', 'low', 'close', 'volume']]
        
        # Insert or replace
        self.conn.execute("""
            INSERT OR REPLACE INTO candles 
            SELECT * FROM df
        """)
        
        logger.info("Inserted candles", symbol=symbol, count=len(df))
    
    def get_candles(self, symbol: str, start_date: Optional[datetime] = None, 
                   end_date: Optional[datetime] = None, interval: str = "15m"):
        """Retrieve candle data from database
        
        Args:
            symbol: Trading symbol
            start_date: Start date filter (optional)
            end_date: End date filter (optional)
            interval: Timeframe (default: 15m)
        
        Returns:
            DataFrame with candle data
        """
        query = """
            SELECT ts, open, high, low, close, volume
            FROM candles
            WHERE symbol = ?
            AND interval = ?
        """
        params = [symbol, interval]
        
        if start_date:
            query += " AND ts >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND ts <= ?"
            params.append(end_date)
        
        query += " ORDER BY ts ASC"
        
        df = self.conn.execute(query, params).df()
        
        logger.info("Retrieved candles", symbol=symbol, count=len(df))
        return df
    
    def insert_features(self, features_df, symbol: str, interval: str = "15m"):
        """Insert computed features into database
        
        Args:
            features_df: DataFrame with feature columns
            symbol: Trading symbol
            interval: Timeframe
        """
        if features_df.empty:
            return
        
        df = features_df.copy()
        df['symbol'] = symbol
        df['interval'] = interval
        
        # Insert or replace
        self.conn.execute("""
            INSERT OR REPLACE INTO features
            SELECT * FROM df
        """)
        
        logger.info("Inserted features", symbol=symbol, count=len(df))
    
    def get_features(self, symbol: str, start_date: Optional[datetime] = None,
                    end_date: Optional[datetime] = None, interval: str = "15m"):
        """Retrieve feature data from database"""
        query = """
            SELECT *
            FROM features
            WHERE symbol = ?
            AND interval = ?
        """
        params = [symbol, interval]
        
        if start_date:
            query += " AND ts >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND ts <= ?"
            params.append(end_date)
        
        query += " ORDER BY ts ASC"
        
        return self.conn.execute(query, params).df()
    
    def insert_backtest_result(self, strategy_id: str, symbol: str, 
                              start_date: datetime, end_date: datetime,
                              initial_capital: float, params: Dict,
                              metrics: Dict, trades: List[Dict],
                              equity_curve: List[Dict]):
        """Store backtest results"""
        backtest_id = str(uuid.uuid4())
        
        self.conn.execute("""
            INSERT INTO backtests 
            (id, strategy_id, symbol, start_date, end_date, initial_capital, 
             params, metrics, trades, equity_curve)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            backtest_id,
            strategy_id,
            symbol,
            start_date,
            end_date,
            initial_capital,
            json.dumps(params),
            json.dumps(metrics),
            json.dumps(trades),
            json.dumps(equity_curve)
        ])
        
        logger.info("Stored backtest result", backtest_id=backtest_id)
        return backtest_id
    
    def get_backtest_results(self, strategy_id: Optional[str] = None, 
                            symbol: Optional[str] = None, limit: int = 100):
        """Retrieve backtest results"""
        query = "SELECT * FROM backtests WHERE 1=1"
        params = []
        
        if strategy_id:
            query += " AND strategy_id = ?"
            params.append(strategy_id)
        
        if symbol:
            query += " AND symbol = ?"
            params.append(symbol)
        
        query += " ORDER BY run_at DESC LIMIT ?"
        params.append(limit)
        
        return self.conn.execute(query, params).df()
    
    def log_audit_event(self, event_type: str, payload: Dict):
        """Log audit event"""
        event_id = str(uuid.uuid4())
        
        self.conn.execute("""
            INSERT INTO audit_logs (id, event_type, payload)
            VALUES (?, ?, ?)
        """, [event_id, event_type, json.dumps(payload)])
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")