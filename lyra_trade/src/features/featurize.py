"""Technical indicator feature engineering"""
import pandas as pd
import numpy as np
from typing import Tuple
import structlog

logger = structlog.get_logger()


def ema(series: pd.Series, span: int) -> pd.Series:
    """Calculate Exponential Moving Average
    
    Args:
        series: Price series
        span: EMA period
    
    Returns:
        EMA series
    """
    return series.ewm(span=span, adjust=False).mean()


def sma(series: pd.Series, period: int) -> pd.Series:
    """Calculate Simple Moving Average"""
    return series.rolling(window=period).mean()


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    """Calculate Relative Strength Index
    
    Args:
        series: Price series
        period: RSI period (default: 14)
    
    Returns:
        RSI series (0-100)
    """
    delta = series.diff()
    
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    
    # Avoid division by zero
    rs = gain / loss.replace(0, np.nan)
    rsi_values = 100 - (100 / (1 + rs))
    
    return rsi_values


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Calculate Average True Range
    
    Args:
        df: DataFrame with high, low, close columns
        period: ATR period (default: 14)
    
    Returns:
        ATR series
    """
    high = df['high']
    low = df['low']
    close = df['close']
    
    # True Range calculation
    tr1 = high - low
    tr2 = abs(high - close.shift())
    tr3 = abs(low - close.shift())
    
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    
    # ATR is the moving average of True Range
    atr_values = tr.rolling(window=period).mean()
    
    return atr_values


def vwap(df: pd.DataFrame) -> pd.Series:
    """Calculate Volume Weighted Average Price
    
    Args:
        df: DataFrame with high, low, close, volume columns
    
    Returns:
        VWAP series
    """
    typical_price = (df['high'] + df['low'] + df['close']) / 3
    
    # VWAP = cumulative(typical_price * volume) / cumulative(volume)
    # Reset daily for intraday data
    df_copy = df.copy()
    df_copy['date'] = pd.to_datetime(df_copy['ts']).dt.date
    
    vwap_values = []
    for date, group in df_copy.groupby('date'):
        tp = (group['high'] + group['low'] + group['close']) / 3
        cumulative_tp_vol = (tp * group['volume']).cumsum()
        cumulative_vol = group['volume'].cumsum()
        
        # Avoid division by zero
        daily_vwap = cumulative_tp_vol / cumulative_vol.replace(0, np.nan)
        vwap_values.extend(daily_vwap.tolist())
    
    return pd.Series(vwap_values, index=df.index)


def donchian(df: pd.DataFrame, period: int = 20) -> Tuple[pd.Series, pd.Series]:
    """Calculate Donchian Channels
    
    Args:
        df: DataFrame with high, low columns
        period: Lookback period (default: 20)
    
    Returns:
        Tuple of (upper_band, lower_band)
    """
    upper = df['high'].rolling(window=period).max()
    lower = df['low'].rolling(window=period).min()
    
    return upper, lower


def macd(series: pd.Series, fast: int = 12, slow: int = 26, 
         signal: int = 9) -> Tuple[pd.Series, pd.Series, pd.Series]:
    """Calculate MACD (Moving Average Convergence Divergence)
    
    Args:
        series: Price series
        fast: Fast EMA period (default: 12)
        slow: Slow EMA period (default: 26)
        signal: Signal line period (default: 9)
    
    Returns:
        Tuple of (macd_line, signal_line, histogram)
    """
    ema_fast = ema(series, fast)
    ema_slow = ema(series, slow)
    
    macd_line = ema_fast - ema_slow
    signal_line = ema(macd_line, signal)
    histogram = macd_line - signal_line
    
    return macd_line, signal_line, histogram


def bollinger_bands(series: pd.Series, period: int = 20, 
                   std_dev: float = 2.0) -> Tuple[pd.Series, pd.Series, pd.Series]:
    """Calculate Bollinger Bands
    
    Args:
        series: Price series
        period: Moving average period (default: 20)
        std_dev: Standard deviation multiplier (default: 2.0)
    
    Returns:
        Tuple of (upper_band, middle_band, lower_band)
    """
    middle = sma(series, period)
    std = series.rolling(window=period).std()
    
    upper = middle + (std * std_dev)
    lower = middle - (std * std_dev)
    
    return upper, middle, lower


def compute_all_features(df: pd.DataFrame) -> pd.DataFrame:
    """Compute all technical indicators
    
    Args:
        df: DataFrame with OHLCV data (columns: ts, open, high, low, close, volume)
    
    Returns:
        DataFrame with all computed features
    """
    if df.empty:
        return df
    
    features_df = df[['ts']].copy()
    
    try:
        # EMAs
        features_df['ema8'] = ema(df['close'], 8)
        features_df['ema21'] = ema(df['close'], 21)
        features_df['ema50'] = ema(df['close'], 50)
        
        # RSI
        features_df['rsi14'] = rsi(df['close'], 14)
        
        # ATR
        features_df['atr14'] = atr(df, 14)
        
        # VWAP
        features_df['vwap'] = vwap(df)
        
        # Donchian Channels
        donchian_high, donchian_low = donchian(df, 20)
        features_df['donchian_high'] = donchian_high
        features_df['donchian_low'] = donchian_low
        
        # MACD
        macd_line, signal_line, histogram = macd(df['close'])
        features_df['macd'] = macd_line
        features_df['macd_signal'] = signal_line
        features_df['macd_hist'] = histogram
        
        # Bollinger Bands
        bb_upper, bb_middle, bb_lower = bollinger_bands(df['close'])
        features_df['bollinger_upper'] = bb_upper
        features_df['bollinger_middle'] = bb_middle
        features_df['bollinger_lower'] = bb_lower
        
        # Fill NaN with forward fill then backward fill
        features_df = features_df.fillna(method='ffill').fillna(method='bfill')
        
        logger.info("Computed all features", rows=len(features_df))
        
    except Exception as e:
        logger.error("Error computing features", error=str(e))
        raise
    
    return features_df