from fastapi import FastAPI

from app.routers import auth, debts, monitoring, settings

app = FastAPI(title="Qarz monitoringi API", version="1.0.0", description="Qarzlarni hisoblash va kuzatish uchun backend API.")
app.include_router(auth.router)
app.include_router(settings.router)
app.include_router(debts.router)
app.include_router(monitoring.router)
