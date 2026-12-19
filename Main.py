
import sqlite3
import json
import hashlib
import uuid

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Idempotent Payment API")

DB_NAME = "payments.db"


def get_db():
    conn = sqlite3.connect(DB_NAME, timeout=30)
    conn.execute("PRAGMA busy_timeout = 30000")
    return conn


def create_tables():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            id TEXT PRIMARY KEY,
            amount REAL NOT NULL,
            currency TEXT NOT NULL,
            status TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS idempotency_keys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            idempotency_key TEXT NOT NULL UNIQUE,
            request_hash TEXT NOT NULL,
            response_json TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


create_tables()


class PaymentRequest(BaseModel):
    amount: float = Field(gt=0)
    currency: str = Field(min_length=3, max_length=3)


@app.post("/payment")
def create_payment(
    payment: PaymentRequest,
    idempotency_key: str = Header(..., alias="Idempotency-Key")
):
    if not idempotency_key.strip():
        raise HTTPException(400, "Idempotency key is required")

    request_data = payment.model_dump()

    request_hash = hashlib.sha256(
        json.dumps(request_data, sort_keys=True).encode()
    ).hexdigest()

    conn = get_db()

    try:
        conn.execute("BEGIN IMMEDIATE")

        existing = conn.execute("""
            SELECT request_hash, response_json
            FROM idempotency_keys
            WHERE idempotency_key = ?
        """, (idempotency_key,)).fetchone()

        if existing:
            old_hash, old_response = existing

            if old_hash != request_hash:
                raise HTTPException(
                    409,
                    "Same key used with different payment data"
                )

            conn.commit()
            return json.loads(old_response)

        payment_id = str(uuid.uuid4())

        response = {
            "payment_id": payment_id,
            "amount": payment.amount,
            "currency": payment.currency,
            "status": "SUCCESS",
            "message": "Payment processed successfully"
        }

        conn.execute("""
            INSERT INTO payments
            (id, amount, currency, status)
            VALUES (?, ?, ?, ?)
        """, (
            payment_id,
            payment.amount,
            payment.currency,
            "SUCCESS"
        ))

        conn.execute("""
            INSERT INTO idempotency_keys
            (idempotency_key, request_hash, response_json)
            VALUES (?, ?, ?)
        """, (
            idempotency_key,
            request_hash,
            json.dumps(response)
        ))

        conn.commit()
        return response

    except HTTPException:
        conn.rollback()
        raise

    except Exception:
        conn.rollback()
        raise HTTPException(500, "Payment processing failed")

    finally:
        conn.close()


@app.get("/")
def home():
    return {"message": "Idempotent Payment API is running"}
    
