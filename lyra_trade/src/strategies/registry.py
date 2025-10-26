"""Strategy registry for managing strategies"""
from typing import Dict, Type, List
import structlog

logger = structlog.get_logger()


class StrategyRegistry:
    """Registry for trading strategies"""
    
    _strategies: Dict[str, Type] = {}
    
    @classmethod
    def register(cls, name: str):
        """Decorator to register a strategy
        
        Usage:
            @StrategyRegistry.register('my_strategy')
            class MyStrategy(BaseStrategy):
                ...
        """
        def decorator(strategy_class):
            cls._strategies[name] = strategy_class
            logger.info(f"Registered strategy: {name}")
            return strategy_class
        return decorator
    
    @classmethod
    def get_strategy(cls, name: str):
        """Get strategy class by name"""
        if name not in cls._strategies:
            raise ValueError(f"Strategy '{name}' not found in registry")
        return cls._strategies[name]
    
    @classmethod
    def list_strategies(cls) -> List[str]:
        """List all registered strategies"""
        return list(cls._strategies.keys())
    
    @classmethod
    def get_all_strategies(cls) -> Dict[str, Type]:
        """Get all registered strategies"""
        return cls._strategies.copy()