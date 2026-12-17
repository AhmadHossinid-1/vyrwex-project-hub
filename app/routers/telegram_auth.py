import hashlib
import hmac
import json
import urllib.parse
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.schemas import AuthTokenResponse, TelegramAuthRequest
from app.auth import SECRET_KEY, ALGORITHM
from jose import jwt, JWTError

router = APIRouter(prefix="/api/auth", tags=["Telegram Auth"])

def create_user_token(user: User) -> str:
    payload = {
        "sub": str(user.id),
        "telegram_id": user.telegram_id,
        "username": user.username
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def parse_telegram_init_data(init_data: str) -> dict:
    parsed = urllib.parse.parse_qs(init_data)
    result = {}
    for k, v in parsed.items():
        if v:
            result[k] = v[0]
    if "user" in result:
        try:
            result["user"] = json.loads(result["user"])
        except Exception:
            pass
    return result

@router.post("/telegram", response_model=AuthTokenResponse)
def authenticate_telegram(req: TelegramAuthRequest, db: Session = Depends(get_db)):
    tg_id = req.telegram_id
    username = req.username
    first_name = req.first_name

    if req.init_data:
        parsed = parse_telegram_init_data(req.init_data)
        user_info = parsed.get("user", {})
        if isinstance(user_info, dict):
            tg_id = user_info.get("id", tg_id)
            username = user_info.get("username", username)
            first_name = user_info.get("first_name", first_name)

    # Fallback default user for browser demo / direct open
    if not tg_id:
        tg_id = 999999
        first_name = first_name or "تست تریدر"
        username = username or "demo_trader"

    user = db.query(User).filter(User.telegram_id == tg_id).first()
    if not user:
        user = User(
            telegram_id=tg_id,
            username=username,
            first_name=first_name,
            demo_balance=10000.0
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        if username and user.username != username:
            user.username = username
        if first_name and user.first_name != first_name:
            user.first_name = first_name
        db.commit()

    token = create_user_token(user)
    return AuthTokenResponse(
        access_token=token,
        user_id=user.id,
        telegram_id=user.telegram_id,
        first_name=user.first_name,
        demo_balance=user.demo_balance
    )

def get_current_user(
    authorization: Optional[str] = Header(None),
    telegram_id: Optional[int] = None,
    db: Session = Depends(get_db)
) -> User:
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ")[1]
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            user_id = int(payload.get("sub"))
            user = db.query(User).filter(User.id == user_id).first()
            if user:
                return user
        except (JWTError, ValueError):
            pass

    if telegram_id:
        user = db.query(User).filter(User.telegram_id == telegram_id).first()
        if user:
            return user

    # Demo/Fallback user for ease of Telegram Mini App preview
    user = db.query(User).filter(User.telegram_id == 999999).first()
    if not user:
        user = User(
            telegram_id=999999,
            username="demo_trader",
            first_name="تست تریدر",
            demo_balance=10000.0
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user
