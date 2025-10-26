"""VWAP Mean Reversion Strategy"""
import pandas as pd
import numpy as np
from .base import BaseStrategy
from .registry import StrategyRegistry
import structlog

logger = structlog.get_logger()


@StrategyRegistry.register('vwap_mean_revert')
class VWAPMeanReversionStrategy(BaseStrategy):
    """VWAP Mean Reversion Strategy
    
    Entry Logic:
    - Enter LONG when price is below VWAP by threshold% AND RSI < 40
    - Enter SHORT when price is above VWAP by threshold% AND RSI > 60
    
    Exit Logic:
    - Exit when price returns to VWAP
    - Or ATR-based stop loss
    - Or time-based exit (max bars)
    """
    
    def __init__(self, params: dict = None):
        default_params = {
            'vwap_threshold': 0.004,  # 0.4% deviation from VWAP
            'rsi_oversold': 40,
            'rsi_overbought': 60,
            'atr_stop_mult': 1.5,
            'profit_target_mult': 1.0,
            'max_bars': 20  # Max holding period
        }
        
        if params:
            default_params.update(params)
        
        super().__init__(
            name='VWAP Mean Reversion',
            description='Mean reversion strategy based on VWAP deviation with RSI confirmation',
            params=default_params
        )
    
    def generate_signals(self, df: pd.DataFrame, features: pd.DataFrame) -> pd.Series:
        """Generate trading signals
        
        Args:
            df: DataFrame with OHLCV data
            features: DataFrame with computed features
        
        Returns:
            Series with signals: 1 (long), -1 (short), 0 (no position)
        """
        signals = pd.Series(0, index=df.index)
        
        # Get parameters
        vwap_threshold = self.params['vwap_threshold']
        rsi_oversold = self.params['rsi_oversold']
        rsi_overbought = self.params['rsi_overbought']
        
        # Calculate VWAP deviation
        vwap_dev = (df['close'] - features['vwap']) / features['vwap']
        
        # Long signals: price below VWAP + RSI oversold
        long_condition = (vwap_dev < -vwap_threshold) & (features['rsi14'] < rsi_oversold)
        
        # Short signals: price above VWAP + RSI overbought
        short_condition = (vwap_dev > vwap_threshold) & (features['rsi14'] > rsi_overbought)
        
        signals[long_condition] = 1
        signals[short_condition] = -1
        
        # Exit when price returns to VWAP (within small threshold)
        exit_threshold = 0.001  # 0.1%
        exit_condition = abs(vwap_dev) < exit_threshold
        signals[exit_condition] = 0
        
        logger.debug(f"VWAP Mean Revert signals: {signals.value_counts().to_dict()}")
        
        return signals