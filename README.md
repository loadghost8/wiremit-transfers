# Wiremit Transfer Service

A REST API for managing customer transfers to saved recipients. Built with Python, Flask and SQLite as part of the Wiremit Graduate Trainee Engineering Practical Assessment.

## 1. Project Overview

The Wiremit Transfer Service allows customers to send USD to recipients saved under their accounts.

The application supports:

- Customer and recipient validation.
- Transfer fee calculation.
- Transfer creation and retrieval.
- Transfer cancellation.
- Filtering transfers by status.
- Automated testing.
- Docker-based application deployment.
- Continuous Integration using GitHub Actions.

### Business Rules

| Rule | Description |
|---|---|
| Minimum transfer | USD 10.00 |
| Maximum transfer | USD 1,000.00 |
| Transfer fee | 3% of the transfer amount |
| Minimum fee | USD 2.00 |
| Customer total | Transfer amount + fee |
| Initial status | PENDING |

Supported transfer statuses:

- `PENDING`
- `PAID`
- `FAILED`
- `CANCELLED`

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Application language |
| Flask | REST API framework |
| SQLite | Relational database |
| SQL | Database schema and queries |
| Decimal | Accurate monetary calculations |
| Pytest | Automated testing |
| Docker | Application containerisation |
| Docker Compose | Application startup and configuration |
| GitHub Actions | Continuous Integration |
| Git and GitHub | Version control and source code hosting |

## 3. Project Structure

```text
wiremit-transfers/
│
├── app/
│   ├── __init__.py
│   ├── api.py
│   ├── database.py
│   └── fee.py
│
├── database/
│   ├── schema.sql
│   ├── sample_data.sql
│   └── queries.sql
│
├── test/
│   ├── test_api.py
│   └── test_fee.py
│
├── .github/
│   └── workflows/
│       └── tests.yml
│
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── run.py
└── README.md
```

## 4. Database Design

The application uses SQLite.

Three main tables are used:

### Customers

Stores customer information.

- Customer ID (Primary Key)
- Name
- Email
- Created date

### Recipients

Stores recipients saved by customers.

- Recipient ID (Primary Key)
- Customer ID (Foreign Key)
- Name
- Email
- Created date

Each recipient belongs to one customer.

### Transfers

Stores customer transfer transactions.

- Transfer ID (Primary Key)
- Customer ID (Foreign Key)
- Recipient ID (Foreign Key)
- Amount
- Fee
- Total
- Status
- Created date

### Money Storage

Monetary values are stored as integer cents to avoid floating-point precision problems.

For example:

- USD 100.00 is stored as `10000`.
- USD 3.00 is stored as `300`.
- USD 103.00 is stored as `10300`.

The database also uses constraints and foreign keys to protect data integrity.

## 5. Transfer Fee Calculation

The fee is calculated using:

```python
fee = amount * Decimal("0.03")

if fee < Decimal("2.00"):
    fee = Decimal("2.00")
```

The result is rounded to two decimal places using `ROUND_HALF_UP`.

### Example Calculations

| Transfer amount | Fee |
|---:|---:|
| USD 10.00 | USD 2.00 |
| USD 50.00 | USD 2.00 |
| USD 66.67 | USD 2.00 |
| USD 100.00 | USD 3.00 |
| USD 1,000.00 | USD 30.00 |

The `Decimal` module is used instead of ordinary floating-point calculations to improve monetary accuracy.

## 6. API Endpoints

The Flask application provides the following endpoints.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Checks API and database health |
| POST | `/transfers` | Creates a new transfer |
| GET | `/transfers/{id}` | Retrieves a transfer |
| PATCH | `/transfers/{id}/cancel` | Cancels a pending transfer |
| GET | `/customers/{id}/transfers` | Retrieves customer transfers |

### Create a Transfer

**POST `/transfers`**

Request body:

```json
{
  "customerId": 1,
  "recipientId": 1,
  "amount": 100
}
```

Successful response:

```json
{
  "id": 11,
  "customerId": 1,
  "recipientId": 1,
  "amount": "100.00",
  "fee": "3.00",
  "total": "103.00",
  "status": "PENDING"
}
```

HTTP status: `201 Created`

### Retrieve a Transfer

**GET `/transfers/11`**

Returns the transfer details.

If the transfer does not exist, the API returns `404 Not Found`.

### Cancel a Transfer

**PATCH `/transfers/11/cancel`**

A transfer can only be cancelled while its status is `PENDING`.

If the transfer has already been paid, failed or cancelled, the API returns `409 Conflict`.

### Retrieve Customer Transfers

**GET `/customers/1/transfers`**

Returns customer transfers ordered from newest to oldest.

Optional status filter:

```text
GET /customers/1/transfers?status=PENDING
```

Supported filters:

- PENDING
- PAID
- FAILED
- CANCELLED

## 7. Running the Application Locally

### Requirements

- Python 3.12 or later
- pip
- Git

### Step 1: Clone the repository

```bash
git clone https://github.com/loadghost8/wiremit-transfers.git
cd wiremit-transfers
```

### Step 2: Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 3: Initialise the database

```bash
python run.py
```

This creates the database schema and loads the sample data.

### Step 4: Start the Flask API

```bash
python -m flask --app app.api run --debug
```

The API will be available at:

```text
http://127.0.0.1:5000
```

### Step 5: Test the API

Open:

```text
http://127.0.0.1:5000/health
```

Expected response:

```json
{
  "status": "ok"
}
```

## 8. Running with Docker

Docker and Docker Compose can be used to build and run the application.

### Build and start

```bash
docker compose up --build -d
```

### Check running containers

```bash
docker compose ps
```

### View application logs

```bash
docker compose logs api
```

### Test the health endpoint

```bash
curl http://localhost:5000/health
```

### Stop the application

```bash
docker compose down
```

The SQLite database is stored in a persistent Docker volume named `wiremit_data`.

Stopping the application does not delete the database volume.

**Note:** This project uses SQLite, so it does not require a separate database container.

## 9. Environment Configuration

The application supports database configuration through environment variables.

Example `.env.example`:

```env
DATABASE_PATH=/data/wiremit.db
```

Docker Compose uses this configuration to determine where the SQLite database is stored.

No passwords, API keys or other secrets are included in the example environment file.

## 10. Automated Testing

Pytest is used to test the fee calculation and API functionality.

Run all tests:

```bash
python -m pytest -v
```

The test suite covers:

- Health endpoint.
- Successful transfer creation.
- Transfer amount validation.
- Recipient ownership validation, including cross-customer recipient rejection.
- Invalid fractional customer ID rejection.
- Transfer cancellation.
- Transfer not found.
- Fee calculation for different amounts.

The project currently includes 12 automated tests.

## 11. Continuous Integration

GitHub Actions is configured to run automated tests whenever code is pushed or a pull request is created.

Workflow location:

```text
.github/workflows/tests.yml
```

The workflow:

1. Checks out the repository.
2. Sets up Python 3.12.
3. Installs project dependencies.
4. Runs the automated test suite.

This helps identify problems before changes are merged.

## 12. Database Queries

The file `database/queries.sql` contains the three requested reporting queries:

1. Find pending transfers older than one hour, including customer and recipient names.
2. Calculate total transfer amounts and fees per customer for the current month, ordered by highest amount.
3. Find customers who have never sent a transfer.

These queries support transaction monitoring and customer reporting.

## 13. Design Decisions

### SQLite

SQLite was selected because PostgreSQL was not available in the development environment. SQLite was also explicitly permitted in the practical assessment.

### Integer Cents

Money is stored as integer cents to avoid floating-point precision errors.

### Decimal Calculations

Python's `Decimal` module is used for accurate fee calculations.

### Recipient Ownership Validation

The API checks that the selected recipient belongs to the customer creating the transfer. This prevents customers from using another customer's saved recipient.

### Transfer Cancellation

Only transfers with a `PENDING` status can be cancelled. The database update also checks the current status to help prevent invalid state changes.

### Automated Testing

Pytest verifies important business rules and API behaviour.

## 14. Future Improvements

Possible improvements for a production version include:

- Replace SQLite with PostgreSQL.
- Add customer authentication and authorisation.
- Add structured application logging.
- Add API rate limiting.
- Add database migration management.
- Add transaction processing and payment-provider integration.
- Add monitoring and production deployment.
- Add more integration and edge-case tests.

## 15. Repository

GitHub:

https://github.com/loadghost8/wiremit-transfers

---

**Project:** Wiremit Transfer Service
**Assessment:** Graduate Trainee Engineering Practical
**Language:** Python
**Framework:** Flask
**Database:** SQLite
