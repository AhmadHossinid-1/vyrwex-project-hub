from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Trade, User
from app.routers.telegram_auth import get_current_user
from app.schemas import OrderRequest, PortfolioSummary, PositionResponse, TradeHistoryItem
from app.services.trading_service import close_position, execute_order, get_portfolio_summary, reset_portfolio

router = APIRouter(prefix="/api/trading", tags=["Trading"])

@router.get("/portfolio", response_model=PortfolioSummary)
def get_portfolio(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return get_portfolio_summary(db, current_user)

@router.post("/order", response_model=PositionResponse)
def place_order(
    req: OrderRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    pos = execute_order(db, current_user, req.symbol, req.side, req.amount, req.leverage)
    return get_portfolio_summary(db, current_user).positions[0]

@router.post("/positions/{position_id}/close", response_model=PortfolioSummary)
def close_open_position(
    position_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    close_position(db, current_user, position_id)
    return get_portfolio_summary(db, current_user)

@router.get("/history", response_model=List[TradeHistoryItem])
def get_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    trades = db.query(Trade).filter(Trade.user_id == current_user.id).order_by(Trade.created_at.desc()).limit(30).all()
    return trades

@router.post("/reset-balance")
def reset_demo_balance(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    new_balance = reset_portfolio(db, current_user)
    return {"status": "success", "message": "موجودی دمو با موفقیت ریست شد.", "balance": new_balance}
