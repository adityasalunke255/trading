"""Backtesting runner for strategy evaluation"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import structlog
import sys
from pathlib import Path
import argparse
import json

# Add parent to path
ROOT_DIR = Path(__file__).parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src.db.db_client import DatabaseClient
from src.features.featurize import compute_all_features
from src.strategies.registry import StrategyRegistry

# Import all strategies to register them
from src.strategies.vwap_mean_revert import VWAPMeanReversionStrategy
from src.strategies.ema_momentum import EMAMomentumStrategy
from src.strategies.donchian_breakout import DonchianBreakoutStrategy

logger = structlog.get_logger()


class BacktestRunner:
    """Simple vectorized backtesting engine"""
    
    def __init__(self, initial_capital: float = 100000, 
                 commission_pct: float = 0.0002,
                 slippage_pct: float = 0.0005):
        """Initialize backtest runner
        
        Args:
            initial_capital: Starting capital
            commission_pct: Commission as percentage (0.0002 = 0.02%)
            slippage_pct: Slippage as percentage (0.0005 = 0.05%)
        """
        self.initial_capital = initial_capital
        self.commission_pct = commission_pct
        self.slippage_pct = slippage_pct
    
    def run(self, df: pd.DataFrame, features: pd.DataFrame, 
            strategy, lot_size: int = 1) -> Dict:
        """Run backtest for a strategy
        
        Args:
            df: DataFrame with OHLCV data
            features: DataFrame with computed features
            strategy: Strategy instance
            lot_size: Position size multiplier (default: 1)
        
        Returns:
            Dictionary with backtest results
        """
        if df.empty or features.empty:
            logger.warning("Empty dataframe for backtest")
            return {}
        
        # Generate signals
        signals = strategy.generate_signals(df, features)
        
        # Calculate positions (signal changes)
        positions = signals.diff().fillna(signals)
        
        # Calculate returns
        returns = df['close'].pct_change()
        
        # Strategy returns (considering costs)
        strategy_returns = []
        equity = [self.initial_capital]
        trades = []
        
        position = 0
        entry_price = 0
        
        for i in range(1, len(df)):
            current_signal = signals.iloc[i]
            prev_signal = signals.iloc[i-1]
            price = df['close'].iloc[i]
            
            # Check for position change
            if current_signal != prev_signal:
                # Close existing position
                if position != 0:
                    exit_price = price * (1 - np.sign(position) * self.slippage_pct)
                    pnl = position * (exit_price - entry_price) * lot_size
                    commission = abs(position) * exit_price * self.commission_pct * lot_size
                    net_pnl = pnl - commission
                    
                    trades.append({
                        'entry_price': entry_price,
                        'exit_price': exit_price,
                        'position': position,
                        'pnl': net_pnl,
                        'exit_time': df['ts'].iloc[i]
                    })
                    
                    equity.append(equity[-1] + net_pnl)
                    position = 0
                
                # Open new position
                if current_signal != 0:
                    position = current_signal
                    entry_price = price * (1 + np.sign(position) * self.slippage_pct)
                    commission = abs(position) * entry_price * self.commission_pct * lot_size
                    equity[-1] -= commission
            else:
                # Maintain equity
                equity.append(equity[-1])
        
        # Close final position if open
        if position != 0:
            exit_price = df['close'].iloc[-1] * (1 - np.sign(position) * self.slippage_pct)
            pnl = position * (exit_price - entry_price) * lot_size
            commission = abs(position) * exit_price * self.commission_pct * lot_size
            net_pnl = pnl - commission
            
            trades.append({
                'entry_price': entry_price,
                'exit_price': exit_price,
                'position': position,
                'pnl': net_pnl,
                'exit_time': df['ts'].iloc[-1]
            })
            
            equity[-1] += net_pnl
        
        # Calculate metrics
        metrics = self._calculate_metrics(equity, trades)
        
        return {
            'metrics': metrics,
            'trades': trades,
            'equity_curve': equity
        }
    
    def _calculate_metrics(self, equity: List[float], trades: List[Dict]) -> Dict:
        """Calculate performance metrics"""
        if not trades:
            return {
                'total_return': 0,
                'num_trades': 0,
                'win_rate': 0,
                'avg_win': 0,
                'avg_loss': 0,
                'profit_factor': 0,
                'sharpe_ratio': 0,
                'max_drawdown': 0,
                'expectancy': 0
            }
        
        equity_series = pd.Series(equity)
        returns = equity_series.pct_change().dropna()
        
        # Total return
        total_return = (equity[-1] - equity[0]) / equity[0]
        
        # Trade statistics
        pnls = [t['pnl'] for t in trades]
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p < 0]
        
        num_trades = len(trades)
        num_wins = len(wins)
        num_losses = len(losses)
        
        win_rate = num_wins / num_trades if num_trades > 0 else 0
        avg_win = np.mean(wins) if wins else 0
        avg_loss = np.mean(losses) if losses else 0
        
        # Profit factor
        total_wins = sum(wins) if wins else 0
        total_losses = abs(sum(losses)) if losses else 0
        profit_factor = total_wins / total_losses if total_losses > 0 else 0
        
        # Sharpe ratio (annualized, assuming 252 trading days)
        if len(returns) > 1 and returns.std() > 0:
            sharpe_ratio = (returns.mean() / returns.std()) * np.sqrt(252)
        else:
            sharpe_ratio = 0
        
        # Maximum drawdown
        cummax = equity_series.cummax()
        drawdown = (equity_series - cummax) / cummax
        max_drawdown = abs(drawdown.min())
        
        # Expectancy
        expectancy = np.mean(pnls) if pnls else 0
        
        return {
            'total_return': round(total_return, 4),
            'annualized_return': round(total_return * 252 / len(equity), 4),
            'num_trades': num_trades,
            'win_rate': round(win_rate, 4),
            'avg_win': round(avg_win, 2),
            'avg_loss': round(avg_loss, 2),
            'profit_factor': round(profit_factor, 2),
            'sharpe_ratio': round(sharpe_ratio, 2),
            'max_drawdown': round(max_drawdown, 4),
            'expectancy': round(expectancy, 2),
            'total_pnl': round(equity[-1] - equity[0], 2),
            'final_equity': round(equity[-1], 2)
        }


def main():
    """CLI for running backtests"""
    parser = argparse.ArgumentParser(description='Run strategy backtest')
    parser.add_argument('--symbol', type=str, default='NIFTY', help='Symbol to backtest')
    parser.add_argument('--strategy', type=str, default='vwap_mean_revert',
                       choices=StrategyRegistry.list_strategies())
    parser.add_argument('--start', type=str, help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end', type=str, help='End date (YYYY-MM-DD)')
    parser.add_argument('--capital', type=float, default=100000, help='Initial capital')
    
    args = parser.parse_args()
    
    # Load environment
    from dotenv import load_dotenv
    import os
    load_dotenv(ROOT_DIR / '.env')
    
    # Initialize database
    db_path = os.getenv('DB_PATH', 'data/duckdb/lyra_trade.db')
    db_client = DatabaseClient(str(ROOT_DIR / db_path))
    
    try:
        # Parse dates
        start_date = datetime.strptime(args.start, '%Y-%m-%d') if args.start else None
        end_date = datetime.strptime(args.end, '%Y-%m-%d') if args.end else None
        
        # Load data
        print(f"Loading data for {args.symbol}...")
        df = db_client.get_candles(args.symbol, start_date, end_date)
        
        if df.empty:
            print(f"❌ No data found for {args.symbol}. Please fetch data first.")
            return
        
        print(f"Loaded {len(df)} candles")
        
        # Compute features
        print("Computing features...")
        features = compute_all_features(df)
        
        # Initialize strategy
        strategy_class = StrategyRegistry.get_strategy(args.strategy)
        strategy = strategy_class()
        
        print(f"Running backtest: {strategy.name}")
        
        # Run backtest
        runner = BacktestRunner(initial_capital=args.capital)
        results = runner.run(df, features, strategy)
        
        # Display results
        print("\n" + "="*60)
        print(f"BACKTEST RESULTS: {strategy.name}")
        print("="*60)
        
        metrics = results['metrics']
        for key, value in metrics.items():
            print(f"{key:.<40} {value}")
        
        print("="*60)
        
        # Save results
        output_file = ROOT_DIR / f"backtest_{args.symbol}_{args.strategy}.json"
        with open(output_file, 'w') as f:
            # Convert to JSON-serializable format
            save_data = {
                'symbol': args.symbol,
                'strategy': args.strategy,
                'metrics': metrics,
                'num_trades': len(results['trades'])
            }
            json.dump(save_data, f, indent=2)
        
        print(f"\n✅ Results saved to: {output_file}")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        db_client.close()


if __name__ == '__main__':
    main()