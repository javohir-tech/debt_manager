from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import ProfileSettings, SettingsUpdate
from app.security import get_current_user

router = APIRouter(prefix="/api/settings", tags=["Sozlamalar"])


@router.get("/", response_model=ProfileSettings)
def get_settings(user: User = Depends(get_current_user)):
    return user


@router.put("/", response_model=ProfileSettings)
def replace_settings(data: ProfileSettings, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    user.currency = data.currency
    user.reminder_minutes = data.reminder_minutes
    db.commit()
    return user


@router.patch("/", response_model=ProfileSettings)
def update_settings(data: SettingsUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    for name, value in data.model_dump(exclude_unset=True).items():
        setattr(user, name, value)
    db.commit()
    return user
