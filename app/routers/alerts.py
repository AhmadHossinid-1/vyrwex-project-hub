from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.routers.telegram_auth import get_current_user
from app.schemas import AlertResponse, CreateAlertRequest
from app.services.alert_service import check_user_alerts, create_price_alert, delete_alert

router = APIRouter(prefix="/api/alerts", tags=["Alerts"])

@router.get("", response_model=List[AlertResponse])
def list_alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return check_user_alerts(db, current_user)

@router.post("", response_model=AlertResponse)
def add_alert(
    req: CreateAlertRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return create_price_alert(db, current_user, req.symbol, req.target_price, req.condition)

@router.delete("/{alert_id}")
def remove_alert(
    alert_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    delete_alert(db, current_user, alert_id)
    return {"status": "success", "message": "هشدار با موفقیت حذف شد."}
