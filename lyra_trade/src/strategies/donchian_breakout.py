"""Donchian Breakout Strategy"""
import pandas as pd
import numpy as np
from .base import BaseStrategy
from .registry import StrategyRegistry
import structlog

logger = structlog.get_logger()


@StrategyRegistry.register('donchian_breakout')
class DonchianBreakoutStrategy(BaseStrategy):
    """Donchian Channel Breakout Strategy
    
    Entry Logic:
    - Enter LONG when price breaks above Donchian upper channel
    - Enter SHORT when price breaks below Donchian lower channel
    - Optional: ATR filter for volatility
    
    Exit Logic:
    - Exit LONG when price touches opposite channel or middle
    - ATR-based trailing stop
    - Time-based exit
    """
    
    def __init__(self, params: dict = None):
        default_params = {
            'donchian_period': 20,
            'breakout_confirm_bars': 2,  # Number of bars to confirm breakout
            'atr_stop_mult': 2.0,
            'profit_target_mult': 2.0,
            'use_atr_filter': True,
            'atr_min_threshold': 0.01  # Minimum ATR as % of price
        }
        
        if params:
            default_params.update(params)
        
        super().__init__(
            name='Donchian Breakout',
            description='Breakout strategy using Donchian Channels with ATR filter',
            params=default_params
        )
    
    def generate_signals(self, df: pd.DataFrame, features: pd.DataFrame) -> pd.Series:
        """Generate trading signals"""
        signals = pd.Series(0, index=df.index)
        
        # Get Donchian channels
        donchian_high = features['donchian_high']
        donchian_low = features['donchian_low']
        donchian_mid = (donchian_high + donchian_low) / 2
        
        # ATR filter (volatility)
        if self.params['use_atr_filter']:
            atr_pct = features['atr14'] / df['close']
            volatility_ok = atr_pct > self.params['atr_min_threshold']
        else:
            volatility_ok = pd.Series(True, index=df.index)
        
        # Breakout detection
        # Long: close breaks above upper channel
        long_breakout = (df['close'] > donchian_high.shift(1)) & volatility_ok
        
        # Short: close breaks below lower channel
        short_breakout = (df['close'] < donchian_low.shift(1)) & volatility_ok
        
        # Confirm breakout with multiple bars
        if self.params['breakout_confirm_bars'] > 1:
            # Check if price stayed above/below for N bars
            confirm_bars = self.params['breakout_confirm_bars']
            
            long_confirm = pd.Series(False, index=df.index)
            short_confirm = pd.Series(False, index=df.index)
            
            for i in range(confirm_bars, len(df)):
                # Long confirmation: price above upper for N bars
                if all(df['close'].iloc[i-confirm_bars+1:i+1] > donchian_high.iloc[i-confirm_bars:i]):
                    long_confirm.iloc[i] = True
                
                # Short confirmation: price below lower for N bars  
                if all(df['close'].iloc[i-confirm_bars+1:i+1] < donchian_low.iloc[i-confirm_bars:i]):
                    short_confirm.iloc[i] = True
            
            long_breakout = long_breakout & long_confirm
            short_breakout = short_breakout & short_confirm
        
        signals[long_breakout] = 1
        signals[short_breakout] = -1
        
        # Exit conditions
        # Exit long when price touches middle or lower channel
        exit_long = (df['close'] <= donchian_mid)
        
        # Exit short when price touches middle or upper channel
        exit_short = (df['close'] >= donchian_mid)
        
        # Apply exit logic (convert to 0 signal)
        for i in range(1, len(signals)):
            if signals.iloc[i-1] == 1 and exit_long.iloc[i]:
                signals.iloc[i] = 0
            elif signals.iloc[i-1] == -1 and exit_short.iloc[i]:
                signals.iloc[i] = 0
        
        # Forward fill to maintain positions
        signals = signals.replace(0, np.nan).fillna(method='ffill').fillna(0)
        
        logger.debug(f"Donchian Breakout signals: {signals.value_counts().to_dict()}")
        
        return signals