#!/bin/bash
# LyraTrade Mentor - Quick Start Script

echo "🚀 LyraTrade Mentor - Starting..."
echo "================================"

cd /app/lyra_trade

# Check if data exists
if [ ! -f "data/duckdb/lyra_trade.db" ]; then
    echo "📊 No data found. Fetching sample data..."
    python -m src.ingest.fetchers --symbol NIFTY --days 365
    python -m src.ingest.fetchers --symbol BANKNIFTY --days 365
    echo "✅ Sample data loaded"
fi

echo ""
echo "✅ LyraTrade Mentor is running!"
echo ""
echo "📊 Streamlit UI: http://localhost:8501"
echo "📁 Data directory: /app/lyra_trade/data"
echo "📈 Strategies: vwap_mean_revert, ema_momentum, donchian_breakout"
echo ""
echo "To run backtests manually:"
echo "  python -m src.backtest.runner --symbol NIFTY --strategy vwap_mean_revert"
echo ""
echo "Press Ctrl+C to stop"

# Keep script running
tail -f /var/log/supervisor/streamlit.out.log