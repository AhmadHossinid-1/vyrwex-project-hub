from datetime import datetime
from typing import Dict, List
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models import Position, Trade, User
from app.schemas import PortfolioSummary, PositionResponse
from app.services.market_service import get_live_price

def execute_order(db: Session, user: User, symbol: str, side: str, amount: float, leverage: int = 1) -> Position:
    sym = symbol.upper().replace("/", "")
    price = get_live_price(sym)
    position_cost = (price * amount) / leverage

    if user.demo_balance < position_cost:
        raise HTTPException(status_code=400, detail="موجودی حساب دمو برای باز کردن این پوزیشن کافی نیست.")

    user.demo_balance -= position_cost

    position = Position(
        user_id=user.id,
        symbol=sym,
        side=side,
        amount=amount,
        entry_price=price,
        leverage=leverage,
        status="OPEN",
        created_at=datetime.utcnow()
    )
    db.add(position)

    trade = Trade(
        user_id=user.id,
        symbol=sym,
        side=side,
        amount=amount,
        price=price,
        total_cost=position_cost,
        realized_pnl=0.0,
        created_at=datetime.utcnow()
    )
    db.add(trade)
    db.commit()
    db.refresh(position)
    return position

def close_position(db: Session, user: User, position_id: int) -> Position:
    position = db.query(Position).filter(
        Position.id == position_id,
        Position.user_id == user.id,
        Position.status == "OPEN"
    ).first()

    if not position:
        raise HTTPException(status_code=404, detail="پوزیشن فعال یافت نشد.")

    current_price = get_live_price(position.symbol)
    if position.side == "BUY":
        price_diff = current_price - position.entry_price
    else:
        price_diff = position.entry_price - current_price

    raw_pnl = price_diff * position.amount * position.leverage
    initial_margin = (position.entry_price * position.amount) / position.leverage
    returned_cash = max(0.0, initial_margin + raw_pnl)

    position.status = "CLOSED"
    position.closed_price = current_price
    position.realized_pnl = round(raw_pnl, 2)
    position.closed_at = datetime.utcnow()

    user.demo_balance += returned_cash

    close_trade = Trade(
        user_id=user.id,
        symbol=position.symbol,
        side="CLOSE",
        amount=position.amount,
        price=current_price,
        total_cost=initial_margin,
        realized_pnl=round(raw_pnl, 2),
        created_at=datetime.utcnow()
    )
    db.add(close_trade)
    db.commit()
    db.refresh(position)
    return position

def get_portfolio_summary(db: Session, user: User) -> PortfolioSummary:
    open_positions = db.query(Position).filter(
        Position.user_id == user.id,
        Position.status == "OPEN"
    ).all()

    positions_response: List[PositionResponse] = []
    total_unrealized_pnl = 0.0
    locked_margin = 0.0

    for pos in open_positions:
        curr_price = get_live_price(pos.symbol)
        if pos.side == "BUY":
            diff = curr_price - pos.entry_price
        else:
            diff = pos.entry_price - curr_price
        unrealized = diff * pos.amount * pos.leverage
        margin = (pos.entry_price * pos.amount) / pos.leverage
        pnl_pct = (unrealized / margin) * 100 if margin > 0 else 0.0

        total_unrealized_pnl += unrealized
        locked_margin += margin

        positions_response.append(PositionResponse(
            id=pos.id,
            symbol=pos.symbol,
            side=pos.side,
            amount=pos.amount,
            entry_price=pos.entry_price,
            current_price=curr_price,
            leverage=pos.leverage,
            unrealized_pnl=round(unrealized, 2),
            pnl_percentage=round(pnl_pct, 2),
            status=pos.status,
            created_at=pos.created_at
        ))

    closed_positions = db.query(Position).filter(
        Position.user_id == user.id,
        Position.status == "CLOSED"
    ).all()
    total_realized_pnl = sum(p.realized_pnl for p in closed_positions)

    total_equity = round(user.demo_balance + locked_margin + total_unrealized_pnl, 2)

    return PortfolioSummary(
        demo_balance=round(user.demo_balance, 2),
        total_equity=total_equity,
        unrealized_pnl=round(total_unrealized_pnl, 2),
        realized_pnl_total=round(total_realized_pnl, 2),
        open_positions_count=len(open_positions),
        positions=positions_response
    )

def reset_portfolio(db: Session, user: User) -> float:
    # Close open positions
    open_positions = db.query(Position).filter(
        Position.user_id == user.id,
        Position.status == "OPEN"
    ).all()
    for pos in open_positions:
        pos.status = "CLOSED"
        pos.closed_at = datetime.utcnow()
    user.demo_balance = 10000.0
    db.commit()
    return user.demo_balance
