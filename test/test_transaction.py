import datetime
import pytest
from fastapi import status

from test.test_main import client
from main import app
from router.auth import get_current_user
from database import SessionLocal
from models import Transaction, Users


@pytest.fixture(scope="module")
def test_user():
    db = SessionLocal()
    user = Users(
        username="pytest_testuser",
        email="pytest_testuser@example.com",
        hash_password="hashed_test_password",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    def override_get_current_user():
        return {"id": user.id, "username": user.username}

    app.dependency_overrides[get_current_user] = override_get_current_user

    yield user

    app.dependency_overrides.pop(get_current_user, None)
    db.query(Transaction).filter(Transaction.owner_id == user.id).delete()
    db.query(Users).filter(Users.id == user.id).delete()
    db.commit()
    db.close()


@pytest.fixture
def test_transaction(test_user):
    db = SessionLocal()

    transaction = Transaction(
        title="Lunch",
        amount=150.0,
        type="expense",
        category="Food",
        date=datetime.date(2026, 12, 26),
        owner_id=test_user.id,
    )

    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    yield transaction

    db.query(Transaction).filter(Transaction.id == transaction.id).delete()
    db.commit()
    db.close()


def test_read_transactions(test_transaction):
    response = client.get("/transactions")
    assert response.status_code == status.HTTP_200_OK


def test_read_specific_transaction_by_id(test_transaction):
    response = client.get(f"/transactions/{test_transaction.id}")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["id"] == test_transaction.id
    assert data["title"] == test_transaction.title
    assert data["amount"] == test_transaction.amount
    assert data["type"] == test_transaction.type
    assert data["category"] == test_transaction.category
    assert data["date"] == test_transaction.date.isoformat()


def test_create_transaction(test_user):
    request_data = {
        "title": "New Transaction",
        "amount": 500.0,
        "type": "income",
        "category": "Salary",
        "date": "2026-12-27",
    }
    response = client.post("/transactions", json=request_data)
    assert response.status_code == status.HTTP_201_CREATED
    response_data = response.json()
    assert response_data["title"] == request_data["title"]
    assert response_data["amount"] == request_data["amount"]
    assert response_data["type"] == request_data["type"]
    assert response_data["category"] == request_data["category"]
    assert response_data["date"] == request_data["date"]
    assert response_data["owner_id"] == test_user.id

    # Verify it was actually saved in the database
    db = SessionLocal()
    model = (
        db.query(Transaction)
        .filter(Transaction.id == response_data["id"])
        .first()
    )
    assert model is not None
    assert model.title == request_data["title"]
    assert model.amount == request_data["amount"]
    assert model.type == request_data["type"]
    assert model.category == request_data["category"]
    assert model.date == datetime.date.fromisoformat(request_data["date"])
    assert model.owner_id == test_user.id

    # Cleanup so the database stays clean
    db.delete(model)
    db.commit()
    db.close()


def test_update_transaction(test_transaction):
    request_data = {
        "title": "Lunch Updated",
        "amount": 250.0,
        "type": "expense",
        "category": "Dining",
        "date": "2026-12-28",
    }

    response = client.put(
        f"/transactions/{test_transaction.id}", json=request_data
    )
    assert response.status_code == status.HTTP_200_OK

    db = SessionLocal()
    model = (
        db.query(Transaction)
        .filter(Transaction.id == test_transaction.id)
        .first()
    )
    assert model.title == request_data["title"]
    assert model.amount == request_data["amount"]
    assert model.type == request_data["type"]
    assert model.category == request_data["category"]
    assert model.date == datetime.date.fromisoformat(request_data["date"])
    db.close()


def test_delete_transaction(test_transaction):
    response = client.delete(f"/transactions/{test_transaction.id}")
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"message": "Transaction deleted successfully"}

    db = SessionLocal()
    model = (
        db.query(Transaction)
        .filter(Transaction.id == test_transaction.id)
        .first()
    )
    assert model is None
    db.close()
