from typing import List
from fastapi import APIRouter
from app.schemas import MarketTicker, TechnicalSignal
from app.services.market_service import get_all_tickers, get_ticker, get_technical_signals

router = APIRouter(prefix="/api/markets", tags=["Markets"])

@router.get("/tickers", response_model=List[MarketTicker])
def list_tickers():
    return get_all_tickers()

@router.get("/ticker/{symbol}", response_model=MarketTicker)
def read_ticker(symbol: str):
    return get_ticker(symbol)

@router.get("/signals/{symbol}", response_model=TechnicalSignal)
def read_technical_signals(symbol: str):
    return get_technical_signals(symbol)
