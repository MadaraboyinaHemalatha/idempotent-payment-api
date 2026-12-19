# Idempotent-payment-api

Idempotent Payment API using Python FastAPI


## Project Description

This project implements an Idempotent Payment API using Python and FastAPI. It prevents duplicate payment records when the same request is submitted multiple times.

## Technologies Used

- Python
- FastAPI
- SQLite
- Pydantic
- SQL

## Features

1. Payment processing using POST API.
2. Unique idempotency key validation.
3. Stores previous payment responses.
4. Returns the previous response for duplicate requests.
5. Detects different payloads using SHA-256 hashing.
6. Handles concurrent requests using database transactions.
7. Supports transaction commit and rollback.

## API Endpoint

POST /payment

## Sample Request

{
"amount": 500,
"currency": "INR"
}

## Request Header

Idempotency-Key: PAY123

## Expected Behaviour

- First request creates a payment record.
- Repeated request with the same key returns the previous response.
- Same key with different payment details returns HTTP 409 Conflict.
- A different key creates a new payment record.

## Database

Two tables are used:

- payments
- idempotency_keys

## Execution

Install dependencies:

pip install -r requirements.txt

Run the application:

uvicorn main:app --reload

Open API documentation:

http://127.0.0.1:8000/docs

## Conclusion

This project demonstrates how idempotency prevents duplicate payment processing during repeated and concurrent API requests.
