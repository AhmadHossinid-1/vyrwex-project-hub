from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.database import Base, engine
from app.routers import alerts, markets, telegram_auth, trading
import os

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Telegram Trader Mini App API",
    description="پلتفرم مینی‌اپ تلگرام برای معامله‌گران کریپتو و بازارهای مالی",
    version="2.0.0"
)

# Mount routers
app.include_router(telegram_auth.router)
app.include_router(markets.router)
app.include_router(trading.router)
app.include_router(alerts.router)

# Mount static files for Telegram Mini App frontend
static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
def serve_telegram_mini_app():
    return FileResponse(os.path.join(static_dir, "index.html"))

@app.get("/health")
def health_check():
    return {"status": "online", "service": "Telegram Trader Mini App"}
