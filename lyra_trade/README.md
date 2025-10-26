# LyraTrade Mentor

🚀 **A World-Class Local Trading Research & Analysis Platform**

## Overview

LyraTrade Mentor is a comprehensive quantitative trading platform that combines:
- Multi-source market data ingestion (NSEpy, yfinance)
- Advanced technical feature engineering  
- Dynamic strategy backtesting
- AI-powered trading mentor chatbot
- Interactive Streamlit UI with split-pane design (Chart + Chat)

## ✨ Features (Phase 1 - MVP Complete)

✅ **Data Layer**
- 15-minute OHLCV data for Indian markets (NIFTY, BANKNIFTY)
- DuckDB time-series database
- Parquet data archives
- Synthetic intraday data generation for demo

✅ **Technical Analysis**
- EMA (8, 21, 50 periods)
- RSI (14 period)
- ATR (14 period)
- VWAP (intraday)
- Donchian Channels (20 period)
- MACD (12, 26, 9)
- Bollinger Bands (20, 2 std)

✅ **Trading Strategies**
- **VWAP Mean Reversion**: Mean reversion based on VWAP deviation with RSI confirmation
- **EMA Momentum**: Trend-following using EMA crossovers with RSI filter
- **Donchian Breakout**: Channel breakout strategy with ATR volatility filter

✅ **Backtesting Engine**
- Vectorized backtest execution
- Realistic cost modeling (commission + slippage)
- Comprehensive performance metrics
- Equity curve analysis

✅ **AI Trading Mentor**
- OpenAI GPT-4o-mini powered chatbot
- Context-aware responses with backtest data
- Beginner/Advanced modes
- Quick question templates

✅ **Interactive UI**
- Streamlit-based split-pane interface
- Live candlestick charts with Plotly
- Technical indicator overlays
- Real-time backtest visualization
- Integrated chat mentor

## 🚀 Quick Start

### 1. Access the Application

The LyraTrade Mentor Streamlit app is running at:

```
http://localhost:8501
```

**Or use the quick start script:**

```bash
cd /app/lyra_trade
bash start.sh
```

### 2. Using the UI

**Left Panel: Market Analysis**
- View candlestick charts with technical indicators
- Select indicators to overlay (EMA, VWAP, Bollinger, Donchian)
- Run backtests and view performance metrics
- Analyze equity curves

**Right Panel: AI Trading Mentor**
- Ask questions about strategies and results
- Get insights on backtest performance
- Request risk analysis
- Quick question templates available

**Sidebar: Configuration**
- Select symbol (NIFTY, BANKNIFTY)
- Choose date range
- Select strategies to test
- Configure initial capital
- Run backtests

### 3. Workflow Example

1. **Load Data**: Click "Load Data" in sidebar
2. **View Chart**: Select indicators and analyze price action
3. **Select Strategy**: Choose one or more strategies (e.g., VWAP Mean Reversion)
4. **Run Backtest**: Click "Run Backtest" to evaluate performance
5. **Review Results**: Check metrics (Sharpe, Win Rate, Drawdown, etc.)
6. **Ask Mentor**: Chat with AI mentor about results and recommendations

## 📊 Command Line Usage

### Fetch Market Data

```bash
cd /app/lyra_trade

# Fetch NIFTY data (365 days)
python -m src.ingest.fetchers --symbol NIFTY --days 365

# Fetch BANKNIFTY data
python -m src.ingest.fetchers --symbol BANKNIFTY --days 365

# Custom date range
python -m src.ingest.fetchers --symbol NIFTY --start 2024-01-01 --end 2024-12-31
```

### Run Backtests

```bash
# VWAP Mean Reversion strategy
python -m src.backtest.runner --symbol NIFTY --strategy vwap_mean_revert

# EMA Momentum strategy  
python -m src.backtest.runner --symbol BANKNIFTY --strategy ema_momentum

# Donchian Breakout strategy
python -m src.backtest.runner --symbol NIFTY --strategy donchian_breakout

# Custom capital and date range
python -m src.backtest.runner --symbol NIFTY --strategy vwap_mean_revert \
    --start 2024-01-01 --end 2024-12-31 --capital 500000
```

## 📊 Backtest Metrics Explained

- **Total Return**: Net profit/loss as percentage of initial capital
- **Sharpe Ratio**: Risk-adjusted returns (>1 is good, >2 is excellent)
- **Win Rate**: Percentage of profitable trades
- **Profit Factor**: Gross profits / Gross losses (>1.5 is good)
- **Max Drawdown**: Largest peak-to-trough decline
- **Expectancy**: Average profit/loss per trade
- **Num Trades**: Total number of trades executed

## 🛠️ Project Structure

```
lyra_trade/
├── config/              # Configuration files
│   └── default.yaml     # Default settings
├── data/                # Data storage
│   ├── raw/            # Raw OHLCV Parquet files
│   ├── parquet/        # Processed data
│   └── duckdb/         # DuckDB database
├── src/
│   ├── ingest/         # Data fetchers (NSEpy, yfinance)
│   ├── db/             # Database client and schema
│   ├── features/       # Feature engineering (indicators)
│   ├── strategies/     # Trading strategies
│   │   ├── base.py                  # Base strategy class
│   │   ├── registry.py              # Strategy registry
│   │   ├── vwap_mean_revert.py      # VWAP strategy
│   │   ├── ema_momentum.py          # EMA strategy
│   │   └── donchian_breakout.py     # Donchian strategy
│   ├── backtest/       # Backtesting engine
│   │   └── runner.py                # Backtest runner
│   ├── ui/             # Streamlit application
│   │   └── streamlit_app.py         # Main UI
│   └── utils/          # Utilities
│       ├── logger.py                # Structured logging
│       └── ai_mentor.py             # AI mentor chatbot
├── requirements.txt     # Python dependencies
├── .env                 # Environment variables
└── README.md            # This file
```

## ⚙️ Configuration

### Environment Variables (.env)

```bash
# LLM API Keys
EMERGENT_LLM_KEY=sk-emergent-301B34d028d3d673f1
OPENAI_MODEL=gpt-4o-mini

# Data Source
DATA_SOURCE=NSEPY
DEFAULT_SYMBOLS=NIFTY,BANKNIFTY

# Database
DB_ENGINE=duckdb
DB_PATH=data/duckdb/lyra_trade.db

# Backtesting
INITIAL_CAPITAL=100000
COMMISSION_PCT=0.0002
SLIPPAGE_PCT=0.0005

# Risk Management
MAX_RISK_PER_TRADE=0.01
DAILY_LOSS_LIMIT=0.025
```

### Backtest Cost Model

- **Commission**: 0.02% per trade (default)
- **Slippage**: 0.05% per trade (default)
- **Lot Size**: 1 (configurable)

## 🔍 Strategy Details

### 1. VWAP Mean Reversion

**Logic**:
- Enter LONG when price < VWAP by 0.4% AND RSI < 40
- Enter SHORT when price > VWAP by 0.4% AND RSI > 60
- Exit when price returns to VWAP (±0.1%)

**Best For**: Range-bound, low-volatility markets

### 2. EMA Momentum

**Logic**:
- Enter LONG when EMA8 crosses above EMA21 AND RSI > 50
- Enter SHORT when EMA8 crosses below EMA21 AND RSI < 50
- Exit on opposite crossover

**Best For**: Trending markets with clear direction

### 3. Donchian Breakout

**Logic**:
- Enter LONG when price breaks above 20-period high
- Enter SHORT when price breaks below 20-period low
- Exit when price touches Donchian middle band
- ATR filter for volatility confirmation

**Best For**: Volatile markets with strong breakouts

## 🧠 AI Trading Mentor

The mentor can help with:
- Explaining backtest metrics
- Strategy recommendations
- Risk analysis
- Market condition insights
- Trading education

**Example Questions**:
- "What do these results mean?"
- "Why is the Sharpe ratio low?"
- "How can I improve this strategy?"
- "What are the key risks?"
- "Explain win rate vs profit factor"

## 📚 Technologies Used

- **Python 3.11**: Core language
- **Streamlit**: Interactive UI framework
- **DuckDB**: Time-series database
- **Pandas/NumPy**: Data manipulation
- **Plotly**: Interactive charts
- **Emergent Integrations**: LLM integration library
- **OpenAI GPT-4o-mini**: AI mentor
- **StructLog**: Structured logging

## 👥 Development Roadmap

### Phase 1 (Complete) ✅
- Data ingestion and storage
- Technical indicator computation
- 3 base trading strategies
- Vectorized backtesting
- Streamlit UI
- AI mentor chatbot

### Phase 2 (Planned) 🔄
- Monte Carlo risk simulation
- ML-based strategy optimization
- Strategy generator (LLM-powered)
- Walk-forward optimization
- SHAP explainability

### Phase 3 (Future) 📋
- FinBERT sentiment analysis
- Advanced regime detection
- Multi-timeframe analysis
- Portfolio-level backtesting
- Paper trading integration
- Audit logging and compliance

## ⚠️ Important Notes

1. **Demo Data**: Currently uses synthetic intraday data for demonstration. In production, integrate with actual market data APIs.

2. **No Live Trading**: This is an analysis and research platform only. No order execution capabilities.

3. **Risk Disclaimer**: Past performance does not guarantee future results. Always practice proper risk management.

4. **API Keys**: Uses Emergent LLM Key by default. Replace with your own OpenAI key if preferred.

## 🐛 Troubleshooting

### Streamlit not accessible
```bash
sudo supervisorctl status streamlit
sudo supervisorctl restart streamlit
tail -f /var/log/supervisor/streamlit.out.log
```

### No data in database
```bash
cd /app/lyra_trade
python -m src.ingest.fetchers --symbol NIFTY --days 365
```

### Backtest errors
```bash
# Check if data exists
python -c "from src.db.db_client import DatabaseClient; db = DatabaseClient('data/duckdb/lyra_trade.db'); print(db.get_candles('NIFTY').shape)"
```

## 💬 Support

For questions or issues:
1. Check logs: `/var/log/supervisor/streamlit.out.log`
2. Review README troubleshooting section
3. Ensure all dependencies are installed: `pip install -r requirements.txt`

## 🎉 Getting Started Now!

```bash
# Quick 3-step start
cd /app/lyra_trade

# 1. Ensure data is loaded (already done)
# python -m src.ingest.fetchers --symbol NIFTY --days 365

# 2. Run a backtest
python -m src.backtest.runner --symbol NIFTY --strategy vwap_mean_revert

# 3. Launch UI (already running)
# Access at http://localhost:8501
```

---

**Built with ❤️ by E1 - Emergent Agent**

**Version**: 0.1.0 (Phase 1 MVP)

**License**: MIT