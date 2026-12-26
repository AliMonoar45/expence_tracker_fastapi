from typing import Annotated
from fastapi import Depends, APIRouter, HTTPException
from pydantic import BaseModel, Field, EmailStr
from sqlalchemy.orm import Session
from database import SessionLocal
from models import Users
from passlib.context import CryptContext
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from jose import jwt, JWTError
from datetime import timedelta, datetime, timezone


router = APIRouter(prefix="/auth", tags=["Authentication"])

bcrypt_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_bearer = OAuth2PasswordBearer(tokenUrl="/auth/login")

SECRET_KEY = "fdd39b789a94f75be6cd27a709622934e3015c302131ca185bc004b7245e31a6"
ALGORITHM = "HS256"


class CreateUsers(BaseModel):
    username: str = Field( examples=["johndoe"])
    email: EmailStr = Field(examples=["john.doe@example.com"])
    password: str = Field( examples=["StrongPassword123"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]


def authenticate_user(username, password, db):
    user = db.query(Users).filter(Users.username == username).first()

    if user is None:
        return False

    if bcrypt_context.verify(password, user.hash_password):
        return user

    return False


def create_access_token(username: str, user_id: int, expires_delta: timedelta):
    encode = {"sub": username, "id": user_id}

    expires = datetime.now(timezone.utc) + expires_delta

    encode.update({"exp": expires})

    return jwt.encode(encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(token: Annotated[str, Depends(oauth2_bearer)]):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

        username = payload.get("sub")
        user_id = payload.get("id")

        if username is None or user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")

        return {"username": username, "id": user_id}

    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


@router.post("/register", status_code=201)
def create_users(db: db_dependency, new_user: CreateUsers):

    existing_user = (
        db.query(Users)
        .filter((Users.username == new_user.username) | (Users.email == new_user.email))
        .first()
    )

    if existing_user:
        raise HTTPException(status_code=400, detail="Username or email already exists")

    user_model = Users(
        username=new_user.username,
        email=new_user.email,
        hash_password=bcrypt_context.hash(new_user.password),
    )

    db.add(user_model)
    db.commit()
    db.refresh(user_model)

    return {
        "message": "User created successfully",
        "id": user_model.id,
        "username": user_model.username,
        "email": user_model.email,
    }


@router.post("/login")
def login_user(
    db: db_dependency, form_data: Annotated[OAuth2PasswordRequestForm, Depends()]
):

    user = authenticate_user(form_data.username, form_data.password, db)

    if not user:
        raise HTTPException(status_code=401, detail="Failed Authentication")

    token = create_access_token(user.username, user.id, timedelta(minutes=30))

    return {"access_token": token, "token_type": "bearer"}
