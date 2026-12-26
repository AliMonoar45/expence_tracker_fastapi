from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Annotated, Literal, Optional
from pydantic import BaseModel, Field
import models
from database import engine, SessionLocal
from models import Transaction, Users
import datetime
from router.auth import router as auth_router, get_current_user

app = FastAPI()

app.include_router(auth_router)


class TransactionCreate(BaseModel):
    title: str = Field(examples=["Lunch"])
    amount: float = Field(gt=0, examples=[150.0])
    type: Literal["income", "expense"] = Field(examples=["expense"])
    category: str = Field(examples=["Food"])
    date: datetime.date = Field(examples=["2026-12-26"])


class TransactionUpdate(BaseModel):
    title: Optional[str] = Field(default=None, examples=["Lunch"])
    amount: Optional[float] = Field(default=None, gt=0, examples=[150.0])
    type: Optional[Literal["income", "expense"]] = Field(
        default=None, examples=["expense"]
    )
    category: Optional[str] = Field(default=None, examples=["Food"])
    date: Optional[datetime.date] = Field(default=None, examples=["2026-12-26"])


models.Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]


@app.get("/transactions", status_code=200)
def read_transaction(db: db_dependency, user: user_dependency):

    if user is None:
        raise HTTPException(status_code=401, detail="Failed Authentication")

    return db.query(Transaction).filter(Transaction.owner_id == user["id"]).all()


@app.get("/transactions/filter", status_code=200)
def filter_transactions(
    db: db_dependency,
    user: user_dependency,
    type: Optional[Literal["income", "expense"]] = None,
    category: Optional[str] = None,
    minimum_amount: Optional[float] = None,
    maximum_amount: Optional[float] = None,
):
    transactions = db.query(Transaction).filter(Transaction.owner_id == user["id"])

    if type is not None:
        transactions = transactions.filter(Transaction.type == type)

    if category is not None:
        transactions = transactions.filter(Transaction.category == category)

    if minimum_amount is not None:
        transactions = transactions.filter(Transaction.amount >= minimum_amount)

    if maximum_amount is not None:
        transactions = transactions.filter(Transaction.amount <= maximum_amount)

    return transactions.all()


@app.get("/transactions/{transaction_id}", status_code=200)
def read_transaction_by_id(
    db: db_dependency, user: user_dependency, transaction_id: int
):
    if user is None:
        raise HTTPException(status_code=401, detail="Failed Authentication")
    
    transaction_by_id = (
        db.query(Transaction)
        .filter(Transaction.id == transaction_id, Transaction.owner_id == user["id"])
        .first()
    )

    if transaction_by_id is not None:
        return transaction_by_id
    else:
        raise HTTPException(status_code=404, detail="Transaction not found!!!")


@app.post("/transactions", status_code=201)
def create_transactions(
    db: db_dependency, user: user_dependency, new_transactions: TransactionCreate
):
    if user is None:
        raise HTTPException(status_code=401, detail="Failed Authentication")
    
    transactions_model = Transaction(
        **new_transactions.model_dump(), owner_id=user["id"]
    )

    db.add(transactions_model)
    db.commit()
    db.refresh(transactions_model)

    return transactions_model


@app.put("/transactions/{transaction_id}", status_code=200)
def update_transactions_by_id(
    db: db_dependency,
    user: user_dependency,
    transaction_id: int,
    update_transactions: TransactionUpdate,
):
    if user is None:
        raise HTTPException(status_code=401, detail="Failed Authentication")
    
    transaction_by_id = (
        db.query(Transaction)
        .filter(Transaction.id == transaction_id, Transaction.owner_id == user["id"])
        .first()
    )

    if transaction_by_id is None:
        raise HTTPException(status_code=404, detail="Transaction not found!!!")

    update_data = update_transactions.model_dump(exclude_unset=True, exclude_none=True)

    for key, val in update_data.items():
        setattr(transaction_by_id, key, val)

    db.commit()
    db.refresh(transaction_by_id)

    return transaction_by_id


@app.delete("/transactions/{transaction_id}", status_code=200)
def delete_transactions_by_id(
    db: db_dependency, user: user_dependency, transaction_id: int
):
    if user is None:
        raise HTTPException(status_code=401, detail="Failed Authentication")
    
    transaction_by_id = (
        db.query(Transaction)
        .filter(Transaction.id == transaction_id, Transaction.owner_id == user["id"])
        .first()
    )

    if transaction_by_id is None:
        raise HTTPException(status_code=404, detail="Transaction not found!!!")

    db.query(Transaction).filter(
        Transaction.id == transaction_id, Transaction.owner_id == user["id"]
    ).delete()

    db.commit()

    return {"message": "Transaction deleted successfully"}
