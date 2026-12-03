from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import Token, UserCreate, UserRead
from app.security import DUMMY_HASH, create_access_token, get_current_user, password_hash

router = APIRouter(prefix="/api/auth", tags=["Autentifikatsiya"])


@router.post("/register/", response_model=UserRead, status_code=201)
def register(data: UserCreate, db: Session = Depends(get_db)):
    user = User(username=data.username, full_name=data.full_name, hashed_password=password_hash.hash(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Bu username band")
    db.refresh(user)
    return user


@router.post("/login/", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == form.username.strip().lower()))
    valid = password_hash.verify(form.password, user.hashed_password if user else DUMMY_HASH)
    if user is None or not valid:
        raise HTTPException(status_code=401, detail="Username yoki parol noto'g'ri", headers={"WWW-Authenticate": "Bearer"})
    return Token(access_token=create_access_token(user.id))


@router.get("/me/", response_model=UserRead)
def me(user: User = Depends(get_current_user)):
    return user
