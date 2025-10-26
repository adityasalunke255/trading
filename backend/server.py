from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Dict, Optional, Any
import uuid
from datetime import datetime, timezone, timedelta
import sys
import pandas as pd

# Add lyra_trade to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'lyra_trade'))

from src.db.db_client import DatabaseClient
from src.features.featurize import compute_all_features
from src.strategies.registry import StrategyRegistry
from src.backtest.runner import BacktestRunner
from src.utils.ai_mentor import TradingMentor

# Import strategies to register
from src.strategies.vwap_mean_revert import VWAPMeanReversionStrategy
from src.strategies.ema_momentum import EMAMomentumStrategy
from src.strategies.donchian_breakout import DonchianBreakoutStrategy

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Initialize trading components
LYRA_ROOT = Path(__file__).parent.parent / 'lyra_trade'
db_path = LYRA_ROOT / 'data' / 'duckdb' / 'lyra_trade.db'
lyra_db = DatabaseClient(str(db_path))
mentor = TradingMentor()

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StatusCheckCreate(BaseModel):
    client_name: str

class BacktestRequest(BaseModel):
    symbol: str
    strategy: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    initial_capital: float = 100000

class MentorRequest(BaseModel):
    question: str
    context: Optional[Dict[str, Any]] = None

# Trading API Routes
@api_router.get("/")
async def root():
    return {
        "message": "LyraTrade Mentor API",
        "version": "0.1.0",
        "status": "running"
    }

@api_router.get("/strategies")
async def get_strategies():
    """Get list of available strategies"""
    try:
        strategies = StrategyRegistry.list_strategies()
        strategy_details = []
        
        for name in strategies:
            strategy_class = StrategyRegistry.get_strategy(name)
            strategy = strategy_class()
            strategy_details.append({
                "id": name,
                "name": strategy.name,
                "description": strategy.description,
                "params": strategy.params
            })
        
        return {"strategies": strategy_details}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/data/{symbol}")
async def get_market_data(symbol: str, days: int = 30):
    """Get market data for a symbol"""
    try:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        df = lyra_db.get_candles(symbol, start_date, end_date)
        
        if df.empty:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
        
        # Convert to dict for JSON serialization
        data = []
        for _, row in df.iterrows():
            data.append({
                "ts": row['ts'].isoformat() if isinstance(row['ts'], datetime) else str(row['ts']),
                "open": float(row['open']),
                "high": float(row['high']),
                "low": float(row['low']),
                "close": float(row['close']),
                "volume": float(row['volume'])
            })
        
        return {
            "symbol": symbol,
            "count": len(data),
            "data": data[-100:]  # Last 100 candles for chart
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/backtest")
async def run_backtest(request: BacktestRequest):
    """Run backtest for a strategy"""
    try:
        # Parse dates
        if request.start_date:
            start_date = datetime.strptime(request.start_date, '%Y-%m-%d')
        else:
            start_date = datetime.now() - timedelta(days=365)
        
        if request.end_date:
            end_date = datetime.strptime(request.end_date, '%Y-%m-%d')
        else:
            end_date = datetime.now()
        
        # Load data
        df = lyra_db.get_candles(request.symbol, start_date, end_date)
        
        if df.empty:
            raise HTTPException(status_code=404, detail=f"No data found for {request.symbol}")
        
        # Compute features
        features = compute_all_features(df)
        
        # Get strategy
        strategy_class = StrategyRegistry.get_strategy(request.strategy)
        strategy = strategy_class()
        
        # Run backtest
        runner = BacktestRunner(initial_capital=request.initial_capital)
        results = runner.run(df, features, strategy)
        
        # Format equity curve for chart
        equity_data = []
        for i, equity in enumerate(results['equity_curve']):
            equity_data.append({
                "index": i,
                "equity": float(equity)
            })
        
        return {
            "symbol": request.symbol,
            "strategy": request.strategy,
            "metrics": results['metrics'],
            "num_trades": len(results['trades']),
            "equity_curve": equity_data[-200:]  # Last 200 points
        }
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Backtest error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/mentor")
async def ask_mentor(request: MentorRequest):
    """Ask the AI trading mentor"""
    try:
        response = await mentor.ask(request.question, request.context)
        return {"response": response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Original routes
@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.model_dump()
    status_obj = StatusCheck(**status_dict)
    
    doc = status_obj.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    
    _ = await db.status_checks.insert_one(doc)
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find({}, {"_id": 0}).to_list(1000)
    
    for check in status_checks:
        if isinstance(check['timestamp'], str):
            check['timestamp'] = datetime.fromisoformat(check['timestamp'])
    
    return status_checks

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()