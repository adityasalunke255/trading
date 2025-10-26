# LyraTrade Mentor

🚀 **A World-Class Local Trading Research & Analysis Platform**

## Overview

LyraTrade Mentor is a comprehensive trading analysis platform that combines:
- Multi-source market data ingestion (NSEpy, yfinance)
- Advanced technical feature engineering
- Dynamic strategy generation & backtesting
- AI-powered trading mentor (powered by LLMs)
- Interactive Streamlit UI with split-pane design

## Features

### Phase 1 (Current)
- ✅ 15-minute OHLCV data ingestion for Indian markets (NIFTY, BANKNIFTY)
- ✅ Technical indicators: EMA, RSI, ATR, VWAP, Donchian, MACD, Bollinger
- ✅ 3 Base Strategies:
  - VWAP Mean Reversion
  - EMA Momentum
  - Donchian Breakout
- ✅ Vectorized backtesting with realistic costs
- ✅ Interactive Streamlit UI (Chart + Chat)
- ✅ AI Trading Mentor (OpenAI GPT-4o-mini)

### Phase 2 (Planned)
- 🔄 ML-based strategy optimization
- 🔄 Monte Carlo risk simulation
- 🔄 Strategy generator via LLM
- 🔄 SHAP explainability

### Phase 3 (Future)
- 📋 FinBERT sentiment analysis
- 📋 Advanced regime detection
- 📋 Audit logging & reproducibility

## Quick Start

### 1. Installation

```bash
cd /app/lyra_trade
pip install -r requirements.txt
```

### 2. Configuration

```bash
cp .env.example .env
# Edit .env if needed (defaults work out of the box)
```

### 3. Fetch Data

```bash
python -m src.ingest.fetchers --symbol NIFTY --days 365
```

### 4. Launch UI

```bash
streamlit run src/ui/streamlit_app.py
```

## Project Structure

```
lyra_trade/
├── config/              # Configuration files
├── data/                # Data storage
│   ├── raw/            # Raw OHLCV data (Parquet)
│   ├── parquet/        # Processed data
│   └── duckdb/         # DuckDB database
├── src/
│   ├── ingest/         # Data fetchers
│   ├── db/             # Database layer
│   ├── features/       # Feature engineering
│   ├── strategies/     # Trading strategies
│   ├── backtest/       # Backtesting engine
│   ├── ui/             # Streamlit UI
│   └── utils/          # Utilities
└── tests/              # Unit tests
```

## Architecture

- **Data Layer**: DuckDB for time-series storage, Parquet for archives
- **Feature Layer**: Incremental computation of technical indicators
- **Strategy Layer**: Vectorized strategy signals with BaseStrategy interface
- **Backtest Layer**: vectorbt-powered realistic simulations
- **UI Layer**: Streamlit split-pane (Chart left, Mentor chat right)
- **AI Layer**: OpenAI GPT-4o-mini via Emergent LLM Key

## Data Sources

- **Primary**: NSEpy for Indian markets (NIFTY, BANKNIFTY, individual stocks)
- **Fallback**: yfinance for global coverage
- **Timeframe**: 15-minute bars (configurable)

## Usage Examples

### Fetch Historical Data

```bash
python -m src.ingest.fetchers --symbol NIFTY --start 2023-01-01 --end 2024-12-31
```

### Run Backtest

```bash
python -m src.backtest.runner --symbol NIFTY --strategy vwap_mean_revert
```

### Launch Interactive UI

```bash
streamlit run src/ui/streamlit_app.py
```

## Configuration

Edit `config/default.yaml` to customize:
- Feature computation windows
- Backtest cost models
- Risk management parameters
- Strategy ranking weights

## API Keys

By default, uses **Emergent LLM Key** for OpenAI access. To use your own keys:

```bash
# In .env file:
OPENAI_API_KEY=your-key-here
# Remove or comment out EMERGENT_LLM_KEY
```

## Testing

```bash
pytest tests/
```

## Roadmap

- [x] Core data ingestion
- [x] Feature engineering
- [x] Base strategies
- [x] Backtesting engine
- [x] Streamlit UI
- [x] AI mentor chat
- [ ] Monte Carlo simulation
- [ ] ML-based optimization
- [ ] Strategy generator
- [ ] Sentiment analysis

## License

MIT License

## Support

For issues or questions, please open an issue on GitHub.
