
from flask import Flask, jsonify, request
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import sqlite3

from app.database import get_connection
from app.fee import calculate_fee

app = Flask(__name__)

VALID_STATUSES = {"PENDING", "PAID", "FAILED", "CANCELLED"}


def transfer_to_dict(transfer):
    """Convert a database transfer into an API response."""

    return {
        "id": transfer["id"],
        "customerId": transfer["customer_id"],
        "recipientId": transfer["recipient_id"],
        "amount": f'{transfer["amount"] / 100:.2f}',
        "fee": f'{transfer["fee"] / 100:.2f}',
        "total": f'{transfer["total"] / 100:.2f}',
        "status": transfer["status"],
        "createdAt": transfer["created_at"]
    }


def get_transfer_by_id(connection, transfer_id):
    return connection.execute(
        """
        SELECT id, customer_id, recipient_id,
               amount, fee, total, status, created_at
        FROM transfers
        WHERE id = ?
        """,
        (transfer_id,)
    ).fetchone()


# 1. HEALTH CHECK

@app.route("/health", methods=["GET"])
def health():
    connection = None

    try:
        connection = get_connection()
        connection.execute("SELECT 1")

        return jsonify({"status": "ok"}), 200

    except sqlite3.Error:
        return jsonify({
            "status": "error",
            "message": "Database is unavailable"
        }), 503

    finally:
        if connection is not None:
            connection.close()


# 2. CREATE TRANSFER

@app.route("/transfers", methods=["POST"])
def create_transfer():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Request body must be valid JSON"
        }), 400

    customer_id = data.get("customerId")
    recipient_id = data.get("recipientId")
    amount_value = data.get("amount")

    if customer_id is None or recipient_id is None or amount_value is None:
        return jsonify({
            "error": "customerId, recipientId and amount are required"
        }), 400

    try:
        # IDs must be whole numbers. Do not silently turn 1.5 into ID 1.
        if isinstance(customer_id, bool) or isinstance(recipient_id, bool):
            raise ValueError

        customer_id_decimal = Decimal(str(customer_id))
        recipient_id_decimal = Decimal(str(recipient_id))

        if (
            not customer_id_decimal.is_finite()
            or not recipient_id_decimal.is_finite()
            or customer_id_decimal != customer_id_decimal.to_integral_value()
            or recipient_id_decimal != recipient_id_decimal.to_integral_value()
        ):
            raise ValueError

        customer_id = int(customer_id_decimal)
        recipient_id = int(recipient_id_decimal)

        amount = Decimal(str(amount_value))

        if not amount.is_finite():
            raise ValueError

    except (ValueError, TypeError, InvalidOperation):
        return jsonify({
            "error": "Customer ID, recipient ID and amount must be valid numbers"
        }), 400

    if customer_id <= 0 or recipient_id <= 0:
        return jsonify({
            "error": "IDs must be positive integers"
        }), 400

    if amount < Decimal("10") or amount > Decimal("1000"):
        return jsonify({
            "error": "Amount must be between $10 and $1,000"
        }), 400

    amount = amount.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    connection = get_connection()

    try:
        customer = connection.execute(
            "SELECT id FROM customers WHERE id = ?",
            (customer_id,)
        ).fetchone()

        if customer is None:
            return jsonify({
                "error": "Customer not found"
            }), 400

        recipient = connection.execute(
            """
            SELECT id FROM recipients
            WHERE id = ? AND customer_id = ?
            """,
            (recipient_id, customer_id)
        ).fetchone()

        if recipient is None:
            return jsonify({
                "error": "Recipient not found for this customer"
            }), 400

        fee = calculate_fee(amount)
        total = amount + fee

        # Store money as integer cents in SQLite.
        amount_cents = int(amount * 100)
        fee_cents = int(fee * 100)
        total_cents = int(total * 100)

        cursor = connection.execute(
            """
            INSERT INTO transfers
            (customer_id, recipient_id, amount, fee, total, status)
            VALUES (?, ?, ?, ?, ?, 'PENDING')
            """,
            (
                customer_id,
                recipient_id,
                amount_cents,
                fee_cents,
                total_cents
            )
        )

        transfer_id = cursor.lastrowid

        connection.commit()

        transfer = get_transfer_by_id(connection, transfer_id)

        return jsonify(transfer_to_dict(transfer)), 201

    except sqlite3.Error as error:
        connection.rollback()
        print("DATABASE ERROR:", repr(error))

        return jsonify({
            "error": "Could not create transfer"
        }), 500

    finally:
        connection.close()


# 3. GET A SINGLE TRANSFER

@app.route("/transfers/<int:transfer_id>", methods=["GET"])
def get_transfer(transfer_id):
    connection = get_connection()

    try:
        transfer = get_transfer_by_id(connection, transfer_id)

        if transfer is None:
            return jsonify({
                "error": "Transfer not found"
            }), 404

        return jsonify(transfer_to_dict(transfer)), 200

    finally:
        connection.close()


# 4. CANCEL A TRANSFER

@app.route("/transfers/<int:transfer_id>/cancel", methods=["PATCH"])
def cancel_transfer(transfer_id):
    connection = get_connection()

    try:
        transfer = get_transfer_by_id(connection, transfer_id)

        if transfer is None:
            return jsonify({
                "error": "Transfer not found"
            }), 404

        if transfer["status"] != "PENDING":
            return jsonify({
                "error": "Only pending transfers can be cancelled"
            }), 409

        cursor = connection.execute(
            """
            UPDATE transfers
            SET status = 'CANCELLED'
            WHERE id = ? AND status = 'PENDING'
            """,
            (transfer_id,)
        )

        if cursor.rowcount == 0:
            connection.rollback()
            return jsonify({
                "error": "Transfer is no longer pending"
            }), 409

        connection.commit()

        updated_transfer = get_transfer_by_id(
            connection, transfer_id
        )

        return jsonify(transfer_to_dict(updated_transfer)), 200

    except sqlite3.Error as error:
        connection.rollback()
        print("DATABASE ERROR:", repr(error))

        return jsonify({
            "error": "Could not cancel transfer"
        }), 500

    finally:
        connection.close()


# 5. GET CUSTOMER TRANSFER HISTORY

@app.route("/customers/<int:customer_id>/transfers", methods=["GET"])
def get_customer_transfers(customer_id):
    status = request.args.get("status")

    if status is not None:
        status = status.upper()

        if status not in VALID_STATUSES:
            return jsonify({
                "error": "Invalid status. Use PENDING, PAID, FAILED or CANCELLED"
            }), 400

    connection = get_connection()

    try:
        customer = connection.execute(
            "SELECT id FROM customers WHERE id = ?",
            (customer_id,)
        ).fetchone()

        if customer is None:
            return jsonify({
                "error": "Customer not found"
            }), 404

        if status:
            transfers = connection.execute(
                """
                SELECT id, customer_id, recipient_id,
                       amount, fee, total, status, created_at
                FROM transfers
                WHERE customer_id = ? AND status = ?
                ORDER BY created_at DESC, id DESC
                """,
                (customer_id, status)
            ).fetchall()

        else:
            transfers = connection.execute(
                """
                SELECT id, customer_id, recipient_id,
                       amount, fee, total, status, created_at
                FROM transfers
                WHERE customer_id = ?
                ORDER BY created_at DESC, id DESC
                """,
                (customer_id,)
            ).fetchall()

        return jsonify([
            transfer_to_dict(transfer)
            for transfer in transfers
        ]), 200

    finally:
        connection.close()
