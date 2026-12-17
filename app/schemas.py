from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

class MarketTicker(BaseModel):
    symbol: str
    name: str
    price: float
    change_24h: float
    high_24h: float
    low_24h: float
    volume_24h: float
    sparkline: List[float]

class TechnicalSignal(BaseModel):
    symbol: str
    rsi: float
    rsi_status: str
    macd: float
    macd_signal: str
    ma_20: float
    ma_50: float
    trend: str
    overall_signal: str  # STRONG_BUY, BUY, NEUTRAL, SELL, STRONG_SELL
    support: float
    resistance: float

class OrderRequest(BaseModel):
    symbol: str
    side: str = Field(..., pattern="^(BUY|SELL)$")
    amount: float = Field(..., gt=0)
    leverage: int = Field(default=1, ge=1, le=50)

class PositionResponse(BaseModel):
    id: int
    symbol: str
    side: str
    amount: float
    entry_price: float
    current_price: float
    leverage: int
    unrealized_pnl: float
    pnl_percentage: float
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

class PortfolioSummary(BaseModel):
    demo_balance: float
    total_equity: float
    unrealized_pnl: float
    realized_pnl_total: float
    open_positions_count: int
    positions: List[PositionResponse]

class TradeHistoryItem(BaseModel):
    id: int
    symbol: str
    side: str
    amount: float
    price: float
    total_cost: float
    realized_pnl: float
    created_at: datetime

    class Config:
        from_attributes = True

class CreateAlertRequest(BaseModel):
    symbol: str
    target_price: float = Field(..., gt=0)
    condition: str = Field(..., pattern="^(ABOVE|BELOW)$")

class AlertResponse(BaseModel):
    id: int
    symbol: str
    target_price: float
    condition: str
    is_triggered: bool
    created_at: datetime
    triggered_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class TelegramAuthRequest(BaseModel):
    init_data: Optional[str] = None
    telegram_id: Optional[int] = None
    username: Optional[str] = None
    first_name: Optional[str] = None

class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    telegram_id: Optional[int]
    first_name: Optional[str]
    demo_balance: float
