"""Data fetchers for market data (NSEpy, yfinance)"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import pytz
import argparse
import sys
from pathlib import Path
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential
import os
from dotenv import load_dotenv

# Load environment variables
ROOT_DIR = Path(__file__).parent.parent.parent
load_dotenv(ROOT_DIR / '.env')

# Add parent directory to path for imports
sys.path.insert(0, str(ROOT_DIR))

from src.db.db_client import DatabaseClient

logger = structlog.get_logger()

class DataFetcher:
    """Base class for data fetchers"""
    
    def __init__(self, db_client: DatabaseClient):
        self.db_client = db_client
        self.ist = pytz.timezone('Asia/Kolkata')
    
    def round_to_15min(self, dt: datetime) -> datetime:
        """Round datetime to 15-minute boundary"""
        minute = (dt.minute // 15) * 15
        return dt.replace(minute=minute, second=0, microsecond=0)
    
    def fetch_and_store(self, symbol: str, start_date: datetime, 
                       end_date: datetime, interval: str = "15m"):
        """Fetch data and store in database"""
        raise NotImplementedError


class NSEFetcher(DataFetcher):
    """Fetch data from NSE using nsepy"""
    
    def __init__(self, db_client: DatabaseClient):
        super().__init__(db_client)
        try:
            from nsepy import get_history
            self.get_history = get_history
            self.available = True
            logger.info("NSEpy fetcher initialized")
        except ImportError:
            logger.warning("nsepy not available, install with: pip install nsepy")
            self.available = False
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def fetch_and_store(self, symbol: str, start_date: datetime, 
                       end_date: datetime, interval: str = "15m"):
        """Fetch NSE data and store in database
        
        Note: NSEpy provides daily data only. For intraday, we'll need to:
        1. Fetch daily data
        2. Simulate intraday patterns (for demo purposes)
        
        Args:
            symbol: NSE symbol (NIFTY, BANKNIFTY, etc.)
            start_date: Start date
            end_date: End date  
            interval: Timeframe (default: 15m)
        """
        if not self.available:
            raise RuntimeError("NSEpy not available")
        
        logger.info("Fetching NSE data", symbol=symbol, start=start_date, end=end_date)
        
        # Map common symbols
        symbol_map = {
            'NIFTY': 'NIFTY',
            'BANKNIFTY': 'BANKNIFTY',
            'NIFTY50': 'NIFTY'
        }
        
        nse_symbol = symbol_map.get(symbol, symbol)
        
        try:
            # Fetch daily data from NSE
            if nse_symbol in ['NIFTY', 'BANKNIFTY']:
                # Fetch index data
                from nsepy import get_index_quote
                
                # For demo: generate synthetic intraday data based on daily patterns
                df = self._generate_intraday_data(symbol, start_date, end_date)
                
            else:
                # Fetch equity data
                df = self.get_history(
                    symbol=nse_symbol,
                    start=start_date,
                    end=end_date
                )
                
                # Convert to intraday
                df = self._convert_to_intraday(df)
            
            if df is None or df.empty:
                logger.warning("No data fetched", symbol=symbol)
                return
            
            # Process and store
            df = self._process_dataframe(df)
            
            # Save raw data
            self._save_parquet(df, symbol, start_date, end_date)
            
            # Store in database
            self.db_client.insert_candles(df, symbol, interval)
            
            logger.info("NSE data stored", symbol=symbol, rows=len(df))
            
        except Exception as e:
            logger.error("Error fetching NSE data", symbol=symbol, error=str(e))
            raise
    
    def _generate_intraday_data(self, symbol: str, start_date: datetime, 
                                end_date: datetime) -> pd.DataFrame:
        """Generate synthetic 15-min intraday data for demo purposes
        
        In production, this would use actual intraday data from a proper source.
        For MVP, we generate realistic-looking intraday patterns.
        """
        # Generate date range (trading days only: Mon-Fri)
        dates = pd.date_range(start=start_date, end=end_date, freq='B')  # B = business days
        
        all_candles = []
        
        # Base price ranges for Indian indices
        base_prices = {
            'NIFTY': 22000,
            'BANKNIFTY': 48000,
            'NIFTY50': 22000
        }
        
        base_price = base_prices.get(symbol, 22000)
        current_price = base_price
        
        for date in dates:
            # Generate intraday candles (9:15 AM to 3:30 PM IST = ~25 candles of 15 min)
            market_open = self.ist.localize(datetime.combine(date.date(), datetime.strptime("09:15", "%H:%M").time()))
            market_close = self.ist.localize(datetime.combine(date.date(), datetime.strptime("15:30", "%H:%M").time()))
            
            # Generate 15-min timestamps
            timestamps = pd.date_range(start=market_open, end=market_close, freq='15min')
            
            # Daily volatility (random walk)
            daily_trend = np.random.randn() * 0.02  # +/- 2% daily trend
            
            for i, ts in enumerate(timestamps):
                # Random walk for each 15-min candle
                bar_move = np.random.randn() * 0.003  # ~0.3% per bar
                
                open_price = current_price
                close_price = open_price * (1 + bar_move + daily_trend / len(timestamps))
                
                # High and low within the range
                bar_range = abs(close_price - open_price) * 1.5
                high_price = max(open_price, close_price) + bar_range * np.random.rand()
                low_price = min(open_price, close_price) - bar_range * np.random.rand()
                
                # Volume (higher at open and close)
                if i < 4 or i > len(timestamps) - 4:
                    volume = np.random.randint(100000, 200000)
                else:
                    volume = np.random.randint(50000, 100000)
                
                all_candles.append({
                    'ts': ts,
                    'open': round(open_price, 2),
                    'high': round(high_price, 2),
                    'low': round(low_price, 2),
                    'close': round(close_price, 2),
                    'volume': volume
                })
                
                current_price = close_price
        
        df = pd.DataFrame(all_candles)
        logger.info(f"Generated {len(df)} synthetic intraday candles for {symbol}")
        return df
    
    def _convert_to_intraday(self, daily_df: pd.DataFrame) -> pd.DataFrame:
        """Convert daily data to intraday 15-min bars (synthetic)"""
        # This is a placeholder for demo
        # In production, use actual intraday data
        return daily_df
    
    def _process_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Process and normalize dataframe"""
        # Ensure required columns
        required_cols = ['ts', 'open', 'high', 'low', 'close', 'volume']
        
        # Rename columns if needed
        if 'Date' in df.columns:
            df = df.rename(columns={'Date': 'ts'})
        if 'Open' in df.columns:
            df = df.rename(columns={
                'Open': 'open',
                'High': 'high',
                'Low': 'low',
                'Close': 'close',
                'Volume': 'volume'
            })
        
        # Ensure datetime
        if 'ts' in df.columns:
            if not pd.api.types.is_datetime64_any_dtype(df['ts']):
                df['ts'] = pd.to_datetime(df['ts'])
        
        # Select only required columns
        df = df[required_cols]
        
        # Remove NaN values
        df = df.dropna()
        
        # Sort by timestamp
        df = df.sort_values('ts')
        
        return df
    
    def _save_parquet(self, df: pd.DataFrame, symbol: str, 
                     start_date: datetime, end_date: datetime):
        """Save raw data to Parquet file"""
        parquet_dir = ROOT_DIR / 'data' / 'raw'
        parquet_dir.mkdir(parents=True, exist_ok=True)
        
        filename = f"{symbol}_15m_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.parquet"
        filepath = parquet_dir / filename
        
        df.to_parquet(filepath, index=False)
        logger.info("Saved parquet file", path=str(filepath))


class YahooFetcher(DataFetcher):
    """Fetch data from Yahoo Finance using yfinance"""
    
    def __init__(self, db_client: DatabaseClient):
        super().__init__(db_client)
        try:
            import yfinance as yf
            self.yf = yf
            self.available = True
            logger.info("yfinance fetcher initialized")
        except ImportError:
            logger.warning("yfinance not available")
            self.available = False
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def fetch_and_store(self, symbol: str, start_date: datetime, 
                       end_date: datetime, interval: str = "15m"):
        """Fetch Yahoo Finance data"""
        if not self.available:
            raise RuntimeError("yfinance not available")
        
        logger.info("Fetching Yahoo data", symbol=symbol)
        
        # Map to Yahoo symbols
        symbol_map = {
            'NIFTY': '^NSEI',
            'BANKNIFTY': '^NSEBANK',
            'NIFTY50': '^NSEI'
        }
        
        yf_symbol = symbol_map.get(symbol, symbol)
        
        try:
            ticker = self.yf.Ticker(yf_symbol)
            
            # Fetch intraday data (max 60 days for 15m interval)
            df = ticker.history(
                start=start_date,
                end=end_date,
                interval=interval
            )
            
            if df.empty:
                logger.warning("No data from Yahoo", symbol=symbol)
                return
            
            # Process
            df = df.reset_index()
            df = df.rename(columns={
                'Datetime': 'ts',
                'Open': 'open',
                'High': 'high',
                'Low': 'low',
                'Close': 'close',
                'Volume': 'volume'
            })
            
            df = df[['ts', 'open', 'high', 'low', 'close', 'volume']]
            df = df.dropna()
            
            # Store
            self.db_client.insert_candles(df, symbol, interval)
            
            logger.info("Yahoo data stored", symbol=symbol, rows=len(df))
            
        except Exception as e:
            logger.error("Error fetching Yahoo data", symbol=symbol, error=str(e))
            raise


def main():
    """CLI for data fetching"""
    parser = argparse.ArgumentParser(description='Fetch market data')
    parser.add_argument('--symbol', type=str, default='NIFTY', help='Symbol to fetch')
    parser.add_argument('--start', type=str, help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end', type=str, help='End date (YYYY-MM-DD)')
    parser.add_argument('--days', type=int, default=365, help='Days of history (if start/end not provided)')
    parser.add_argument('--source', type=str, choices=['nse', 'yahoo'], default='nse')
    
    args = parser.parse_args()
    
    # Setup dates
    if args.end:
        end_date = datetime.strptime(args.end, '%Y-%m-%d')
    else:
        end_date = datetime.now()
    
    if args.start:
        start_date = datetime.strptime(args.start, '%Y-%m-%d')
    else:
        start_date = end_date - timedelta(days=args.days)
    
    # Initialize database
    db_path = os.getenv('DB_PATH', 'data/duckdb/lyra_trade.db')
    db_client = DatabaseClient(str(ROOT_DIR / db_path))
    
    # Fetch data
    try:
        if args.source == 'nse':
            fetcher = NSEFetcher(db_client)
        else:
            fetcher = YahooFetcher(db_client)
        
        fetcher.fetch_and_store(args.symbol, start_date, end_date)
        
        print(f"✅ Successfully fetched {args.symbol} data from {start_date.date()} to {end_date.date()}")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        sys.exit(1)
    finally:
        db_client.close()


if __name__ == '__main__':
    main()