from datetime import datetime
from typing import List
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models import PriceAlert, User
from app.services.market_service import get_live_price

def create_price_alert(db: Session, user: User, symbol: str, target_price: float, condition: str) -> PriceAlert:
    sym = symbol.upper().replace("/", "")
    alert = PriceAlert(
        user_id=user.id,
        symbol=sym,
        target_price=target_price,
        condition=condition.upper(),
        is_triggered=False,
        created_at=datetime.utcnow()
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert

def check_user_alerts(db: Session, user: User) -> List[PriceAlert]:
    alerts = db.query(PriceAlert).filter(
        PriceAlert.user_id == user.id
    ).all()

    changed = False
    for alert in alerts:
        if not alert.is_triggered:
            curr = get_live_price(alert.symbol)
            if alert.condition == "ABOVE" and curr >= alert.target_price:
                alert.is_triggered = True
                alert.triggered_at = datetime.utcnow()
                changed = True
            elif alert.condition == "BELOW" and curr <= alert.target_price:
                alert.is_triggered = True
                alert.triggered_at = datetime.utcnow()
                changed = True

    if changed:
        db.commit()

    return alerts

def delete_alert(db: Session, user: User, alert_id: int) -> bool:
    alert = db.query(PriceAlert).filter(
        PriceAlert.id == alert_id,
        PriceAlert.user_id == user.id
    ).first()
    if not alert:
        raise HTTPException(status_code=404, detail="هشدار قیمتی یافت نشد.")
    db.delete(alert)
    db.commit()
    return True
