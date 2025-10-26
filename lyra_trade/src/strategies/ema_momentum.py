"""EMA Momentum Strategy"""
import pandas as pd
import numpy as np
from .base import BaseStrategy
from .registry import StrategyRegistry
import structlog

logger = structlog.get_logger()


@StrategyRegistry.register('ema_momentum')
class EMAMomentumStrategy(BaseStrategy):
    """EMA Momentum Strategy
    
    Entry Logic:
    - Enter LONG when fast EMA crosses above slow EMA AND RSI > 50
    - Enter SHORT when fast EMA crosses below slow EMA AND RSI < 50
    
    Exit Logic:
    - Exit on opposite crossover
    - Or ATR-based stop loss
    - Or profit target
    """
    
    def __init__(self, params: dict = None):
        default_params = {
            'ema_fast': 8,
            'ema_slow': 21,
            'rsi_threshold': 50,
            'atr_stop_mult': 2.0,
            'profit_target_mult': 1.5,
            'trend_strength_min': 0.002  # Minimum EMA separation
        }
        
        if params:
            default_params.update(params)
        
        super().__init__(
            name='EMA Momentum',
            description='Trend-following strategy using EMA crossovers with RSI filter',
            params=default_params
        )
    
    def generate_signals(self, df: pd.DataFrame, features: pd.DataFrame) -> pd.Series:
        """Generate trading signals"""
        signals = pd.Series(0, index=df.index)
        
        # Get EMAs based on params
        ema_fast_col = f"ema{self.params['ema_fast']}"
        ema_slow_col = f"ema{self.params['ema_slow']}"
        
        # Use available EMAs (default to ema8 and ema21)
        if ema_fast_col not in features.columns:
            ema_fast_col = 'ema8'
        if ema_slow_col not in features.columns:
            ema_slow_col = 'ema21'
        
        ema_fast = features[ema_fast_col]
        ema_slow = features[ema_slow_col]
        
        # Calculate crossover
        ema_diff = ema_fast - ema_slow
        ema_diff_prev = ema_diff.shift(1)
        
        # Trend strength (relative separation)
        trend_strength = abs(ema_diff) / df['close']
        
        # Long signals: fast crosses above slow + RSI bullish + strong trend
        long_crossover = (ema_diff > 0) & (ema_diff_prev <= 0)
        long_condition = (
            long_crossover & 
            (features['rsi14'] > self.params['rsi_threshold']) &
            (trend_strength > self.params['trend_strength_min'])
        )
        
        # Short signals: fast crosses below slow + RSI bearish + strong trend
        short_crossover = (ema_diff < 0) & (ema_diff_prev >= 0)
        short_condition = (
            short_crossover & 
            (features['rsi14'] < self.params['rsi_threshold']) &
            (trend_strength > self.params['trend_strength_min'])
        )
        
        signals[long_condition] = 1
        signals[short_condition] = -1
        
        # Hold signal until opposite cross
        # Forward fill signals (maintain position)
        signals = signals.replace(0, np.nan).fillna(method='ffill').fillna(0)
        
        logger.debug(f"EMA Momentum signals: {signals.value_counts().to_dict()}")
        
        return signals