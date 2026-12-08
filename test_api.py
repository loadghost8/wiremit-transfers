
import sqlite3
from pathlib import Path

import pytest

from app import api


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Create an isolated test database for each test."""

    database_path = tmp_path / "test.db"

    schema_path = (
        Path(__file__).resolve().parents[1]
        / "database"
        / "schema.sql"
    )

    connection = sqlite3.connect(database_path)
    connection.executescript(schema_path.read_text(encoding="utf-8"))

    connection.execute(
        "INSERT INTO customers (name, email) VALUES (?, ?)",
        ("Test Customer", "test@example.com")
    )

    connection.execute(
        """
        INSERT INTO recipients (customer_id, name, email)
        VALUES (?, ?, ?)
        """,
        (1, "Test Recipient", "recipient@example.com")
    )

    connection.execute(
        "INSERT INTO customers (name, email) VALUES (?, ?)",
        ("Other Customer", "other@example.com")
    )

    connection.execute(
        """
        INSERT INTO recipients (customer_id, name, email)
        VALUES (?, ?, ?)
        """,
        (2, "Other Recipient", "other-recipient@example.com")
    )

    connection.commit()
    connection.close()

    def test_connection():
        conn = sqlite3.connect(database_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    monkeypatch.setattr(api, "get_connection", test_connection)

    api.app.config["TESTING"] = True

    with api.app.test_client() as test_client:
        yield test_client


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_create_transfer_successfully(client):
    response = client.post(
        "/transfers",
        json={
            "customerId": 1,
            "recipientId": 1,
            "amount": 100
        }
    )

    assert response.status_code == 201

    result = response.get_json()

    assert result["amount"] == "100.00"
    assert result["fee"] == "3.00"
    assert result["total"] == "103.00"
    assert result["status"] == "PENDING"


def test_reject_transfer_below_minimum_amount(client):
    response = client.post(
        "/transfers",
        json={
            "customerId": 1,
            "recipientId": 1,
            "amount": 5
        }
    )

    assert response.status_code == 400


def test_reject_recipient_belonging_to_another_customer(client):
    response = client.post(
        "/transfers",
        json={
            "customerId": 1,
            "recipientId": 2,
            "amount": 100
        }
    )

    assert response.status_code == 400


def test_reject_fractional_customer_id(client):
    response = client.post(
        "/transfers",
        json={
            "customerId": 1.5,
            "recipientId": 1,
            "amount": 100
        }
    )

    assert response.status_code == 400


def test_cancel_pending_transfer(client):
    create_response = client.post(
        "/transfers",
        json={
            "customerId": 1,
            "recipientId": 1,
            "amount": 100
        }
    )

    transfer_id = create_response.get_json()["id"]

    response = client.patch(
        f"/transfers/{transfer_id}/cancel"
    )

    assert response.status_code == 200
    assert response.get_json()["status"] == "CANCELLED"


def test_transfer_not_found(client):
    response = client.get("/transfers/9999")

    assert response.status_code == 404
