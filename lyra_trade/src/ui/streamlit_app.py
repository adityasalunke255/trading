"""LyraTrade Mentor - Streamlit UI Application"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import asyncio
from datetime import datetime, timedelta
import sys
from pathlib import Path
import os
from dotenv import load_dotenv

# Setup paths
ROOT_DIR = Path(__file__).parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))
load_dotenv(ROOT_DIR / '.env')

# Import modules
from src.db.db_client import DatabaseClient
from src.features.featurize import compute_all_features
from src.strategies.registry import StrategyRegistry
from src.backtest.runner import BacktestRunner
from src.utils.ai_mentor import TradingMentor

# Import strategies to register
from src.strategies.vwap_mean_revert import VWAPMeanReversionStrategy
from src.strategies.ema_momentum import EMAMomentumStrategy
from src.strategies.donchian_breakout import DonchianBreakoutStrategy

import structlog
logger = structlog.get_logger()

# Page config
st.set_page_config(
    page_title="LyraTrade Mentor",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .strategy-name {
        font-size: 1.2rem;
        font-weight: bold;
        color: #2c3e50;
    }
    .chat-message {
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .user-message {
        background-color: #e3f2fd;
    }
    .mentor-message {
        background-color: #f1f8e9;
    }
</style>
""", unsafe_allow_html=True)


# Initialize session state
if 'db_client' not in st.session_state:
    db_path = os.getenv('DB_PATH', 'data/duckdb/lyra_trade.db')
    st.session_state.db_client = DatabaseClient(str(ROOT_DIR / db_path))

if 'mentor' not in st.session_state:
    st.session_state.mentor = TradingMentor()

if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

if 'current_data' not in st.session_state:
    st.session_state.current_data = None

if 'current_features' not in st.session_state:
    st.session_state.current_features = None

if 'backtest_results' not in st.session_state:
    st.session_state.backtest_results = {}


def load_data(symbol: str, days: int = 365):
    """Load candle data from database"""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    with st.spinner(f"Loading {symbol} data..."):
        df = st.session_state.db_client.get_candles(symbol, start_date, end_date)
    
    if df.empty:
        st.error(f"❌ No data found for {symbol}. Please fetch data first using the data ingestion module.")
        return None, None
    
    # Compute features
    with st.spinner("Computing technical indicators..."):
        features = compute_all_features(df)
    
    st.session_state.current_data = df
    st.session_state.current_features = features
    
    return df, features


def create_chart(df: pd.DataFrame, features: pd.DataFrame, indicators: list = None):
    """Create interactive price chart with indicators"""
    
    # Create subplots
    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.05,
        row_heights=[0.7, 0.3],
        subplot_titles=('Price & Indicators', 'Volume')
    )
    
    # Candlestick chart
    fig.add_trace(
        go.Candlestick(
            x=df['ts'],
            open=df['open'],
            high=df['high'],
            low=df['low'],
            close=df['close'],
            name='Price'
        ),
        row=1, col=1
    )
    
    # Add indicators
    if indicators and features is not None:
        colors = ['blue', 'orange', 'green', 'red', 'purple']
        
        for i, indicator in enumerate(indicators):
            if indicator in features.columns:
                fig.add_trace(
                    go.Scatter(
                        x=features['ts'],
                        y=features[indicator],
                        name=indicator.upper(),
                        line=dict(color=colors[i % len(colors)], width=1.5)
                    ),
                    row=1, col=1
                )
    
    # Volume bars
    fig.add_trace(
        go.Bar(
            x=df['ts'],
            y=df['volume'],
            name='Volume',
            marker_color='rgba(0, 150, 255, 0.5)'
        ),
        row=2, col=1
    )
    
    # Update layout
    fig.update_layout(
        height=600,
        xaxis_rangeslider_visible=False,
        hovermode='x unified',
        template='plotly_white',
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    
    fig.update_xaxes(title_text="Date", row=2, col=1)
    fig.update_yaxes(title_text="Price", row=1, col=1)
    fig.update_yaxes(title_text="Volume", row=2, col=1)
    
    return fig


def run_backtest(df: pd.DataFrame, features: pd.DataFrame, 
                strategy_name: str, initial_capital: float):
    """Run backtest for a strategy"""
    
    # Get strategy
    strategy_class = StrategyRegistry.get_strategy(strategy_name)
    strategy = strategy_class()
    
    # Run backtest
    runner = BacktestRunner(initial_capital=initial_capital)
    results = runner.run(df, features, strategy)
    
    return results, strategy


def display_metrics(metrics: dict):
    """Display backtest metrics in a nice format"""
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Total Return",
            f"{metrics['total_return']*100:.2f}%",
            delta=None
        )
        st.metric(
            "Sharpe Ratio",
            f"{metrics['sharpe_ratio']:.2f}"
        )
    
    with col2:
        st.metric(
            "Win Rate",
            f"{metrics['win_rate']*100:.1f}%"
        )
        st.metric(
            "Profit Factor",
            f"{metrics['profit_factor']:.2f}"
        )
    
    with col3:
        st.metric(
            "Max Drawdown",
            f"{metrics['max_drawdown']*100:.2f}%",
            delta=None,
            delta_color="inverse"
        )
        st.metric(
            "Num Trades",
            f"{metrics['num_trades']}"
        )
    
    with col4:
        st.metric(
            "Total PnL",
            f"₹{metrics['total_pnl']:,.0f}"
        )
        st.metric(
            "Expectancy",
            f"₹{metrics['expectancy']:.2f}"
        )


# ==================== MAIN APP ====================

def main():
    """Main Streamlit application"""
    
    # Header
    st.markdown('<div class="main-header">📈 LyraTrade Mentor</div>', unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #7f8c8d;'>AI-Powered Trading Research & Analysis Platform</p>", unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # Symbol selection
        symbol = st.selectbox(
            "Select Symbol",
            options=['NIFTY', 'BANKNIFTY', 'NIFTY50'],
            index=0
        )
        
        # Date range
        days = st.slider("Days of History", min_value=30, max_value=730, value=365, step=30)
        
        # Mode selection
        mode = st.radio(
            "Mode",
            options=['🌱 Beginner', '🚀 Advanced'],
            index=0
        )
        
        # Load data button
        if st.button("📊 Load Data", use_container_width=True):
            df, features = load_data(symbol, days)
            if df is not None:
                st.success(f"✅ Loaded {len(df)} candles")
        
        st.divider()
        
        # Strategy selection
        st.subheader("🎯 Strategies")
        
        available_strategies = StrategyRegistry.list_strategies()
        selected_strategies = st.multiselect(
            "Select Strategies",
            options=available_strategies,
            default=available_strategies[:1]
        )
        
        # Backtest settings
        st.subheader("🧮 Backtest Settings")
        initial_capital = st.number_input(
            "Initial Capital (₹)",
            min_value=10000,
            max_value=10000000,
            value=100000,
            step=10000
        )
        
        # Run backtest
        if st.button("🚀 Run Backtest", use_container_width=True, type="primary"):
            if st.session_state.current_data is None:
                st.error("❌ Please load data first")
            else:
                with st.spinner("Running backtest..."):
                    for strategy_name in selected_strategies:
                        results, strategy = run_backtest(
                            st.session_state.current_data,
                            st.session_state.current_features,
                            strategy_name,
                            initial_capital
                        )
                        st.session_state.backtest_results[strategy_name] = {
                            'results': results,
                            'strategy': strategy
                        }
                st.success("✅ Backtest completed!")
                st.rerun()
    
    # Main content area - Two columns
    col_left, col_right = st.columns([2, 1])
    
    # LEFT COLUMN: Chart and Analysis
    with col_left:
        st.header("📊 Market Analysis")
        
        if st.session_state.current_data is not None:
            df = st.session_state.current_data
            features = st.session_state.current_features
            
            # Indicator selection
            indicators = st.multiselect(
                "Select Indicators",
                options=['ema8', 'ema21', 'ema50', 'vwap', 'bollinger_upper', 'bollinger_lower',
                        'donchian_high', 'donchian_low'],
                default=['ema21', 'vwap']
            )
            
            # Create and display chart
            fig = create_chart(df, features, indicators)
            st.plotly_chart(fig, use_container_width=True)
            
            # Backtest results
            if st.session_state.backtest_results:
                st.subheader("🏆 Backtest Results")
                
                # Display results for each strategy
                for strategy_name, data in st.session_state.backtest_results.items():
                    with st.expander(f"📊 {data['strategy'].name}", expanded=True):
                        metrics = data['results']['metrics']
                        display_metrics(metrics)
                        
                        # Equity curve
                        equity = data['results']['equity_curve']
                        equity_df = pd.DataFrame({
                            'Equity': equity,
                            'Index': range(len(equity))
                        })
                        
                        fig_equity = go.Figure()
                        fig_equity.add_trace(go.Scatter(
                            x=equity_df['Index'],
                            y=equity_df['Equity'],
                            mode='lines',
                            name='Equity',
                            line=dict(color='green', width=2)
                        ))
                        fig_equity.update_layout(
                            title="Equity Curve",
                            xaxis_title="Trades",
                            yaxis_title="Equity (₹)",
                            height=300,
                            template='plotly_white'
                        )
                        st.plotly_chart(fig_equity, use_container_width=True)
        else:
            st.info("👈 Please load data from the sidebar to begin")
    
    # RIGHT COLUMN: Mentor Chat
    with col_right:
        st.header("🧠 AI Trading Mentor")
        
        # Chat interface
        chat_container = st.container(height=400)
        
        with chat_container:
            for message in st.session_state.chat_history:
                if message['role'] == 'user':
                    st.markdown(f"<div class='chat-message user-message'><b>You:</b> {message['content']}</div>", 
                              unsafe_allow_html=True)
                else:
                    st.markdown(f"<div class='chat-message mentor-message'><b>Mentor:</b> {message['content']}</div>", 
                              unsafe_allow_html=True)
        
        # Chat input
        user_question = st.chat_input("Ask the mentor anything...")
        
        if user_question:
            # Add user message
            st.session_state.chat_history.append({
                'role': 'user',
                'content': user_question
            })
            
            # Prepare context
            context = {'symbol': symbol}
            
            if st.session_state.backtest_results:
                # Add latest backtest results to context
                latest_strategy = list(st.session_state.backtest_results.keys())[0]
                context['strategy'] = latest_strategy
                context['metrics'] = st.session_state.backtest_results[latest_strategy]['results']['metrics']
            
            # Get mentor response
            with st.spinner("🧠 Mentor is thinking..."):
                response = asyncio.run(st.session_state.mentor.ask(user_question, context))
            
            # Add mentor response
            st.session_state.chat_history.append({
                'role': 'mentor',
                'content': response
            })
            
            st.rerun()
        
        # Quick questions
        st.subheader("💡 Quick Questions")
        
        quick_questions = [
            "What do these backtest results mean?",
            "How can I improve this strategy?",
            "What are the key risks?",
            "Explain Sharpe ratio in simple terms"
        ]
        
        for q in quick_questions:
            if st.button(q, use_container_width=True):
                st.session_state.chat_history.append({'role': 'user', 'content': q})
                
                context = {'symbol': symbol}
                if st.session_state.backtest_results:
                    latest_strategy = list(st.session_state.backtest_results.keys())[0]
                    context['strategy'] = latest_strategy
                    context['metrics'] = st.session_state.backtest_results[latest_strategy]['results']['metrics']
                
                response = asyncio.run(st.session_state.mentor.ask(q, context))
                st.session_state.chat_history.append({'role': 'mentor', 'content': response})
                st.rerun()


if __name__ == '__main__':
    main()