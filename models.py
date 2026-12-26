from database import Base
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Float, DATE


class Users(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String, unique=True)
    email = Column(String, unique=True)
    hash_password = Column(String)


class Transaction(Base):
    __tablename__ = "transaction"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String)
    amount = Column(Float)
    type = Column(String)
    category = Column(String)
    date = Column(DATE)
    owner_id = Column(Integer, ForeignKey("users.id"))
