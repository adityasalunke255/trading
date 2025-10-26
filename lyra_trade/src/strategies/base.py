"""Base strategy class for LyraTrade"""
from abc import ABC, abstractmethod
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional
import structlog

logger = structlog.get_logger()


class BaseStrategy(ABC):
    """Abstract base class for trading strategies"""
    
    def __init__(self, name: str, description: str, params: Dict[str, Any]):
        """Initialize strategy
        
        Args:
            name: Strategy name
            description: Strategy description
            params: Strategy parameters
        """
        self.name = name
        self.description = description
        self.params = params
        self.strategy_id = f"{name}_{id(self)}"
    
    @abstractmethod
    def generate_signals(self, df: pd.DataFrame, features: pd.DataFrame) -> pd.Series:
        """Generate trading signals
        
        Args:
            df: DataFrame with OHLCV data
            features: DataFrame with computed features
        
        Returns:
            Series with signals: 1 (long), -1 (short), 0 (no position)
        """
        pass
    
    def position_size(self, account_balance: float, atr: float, 
                     risk_pct: float = 0.01, lot_value: float = 1.0) -> int:
        """Calculate position size based on risk
        
        Args:
            account_balance: Current account balance
            atr: Current ATR value
            risk_pct: Risk per trade as fraction (default: 0.01 = 1%)
            lot_value: Value of 1 lot (default: 1.0)
        
        Returns:
            Number of lots to trade
        """
        risk_cash = account_balance * risk_pct
        stop_value = atr * lot_value
        
        if stop_value <= 0:
            return 0
        
        num_lots = int(risk_cash // stop_value)
        return max(0, num_lots)
    
    def get_params(self) -> Dict[str, Any]:
        """Get strategy parameters"""
        return self.params
    
    def __repr__(self):
        return f"{self.__class__.__name__}(name='{self.name}', params={self.params})"