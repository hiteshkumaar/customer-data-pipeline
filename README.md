# Customer Data Pipeline

A data pipeline built with **Flask**, **FastAPI**, and **PostgreSQL** — all orchestrated via **Docker Compose**.

```
Flask Mock Server (port 5000) → FastAPI Pipeline (port 8000) → PostgreSQL (port 5432)
```

---

## Prerequisites

- Docker Desktop (running)
- Docker Compose v2+

---

## Quick Start

```bash
# Clone / navigate to project root
cd project-root

# Build and start all services
docker-compose up -d --build

# Verify all containers are running
docker-compose ps
```

---

## Services

| Service | Port | Description |
|---------|------|-------------|
| `mock-server` | 5000 | Flask REST API serving 22 customers from JSON |
| `pipeline-service` | 8000 | FastAPI ingestion pipeline + query API |
| `postgres` | 5432 | PostgreSQL 15 database |

---

## API Reference

### Flask Mock Server (`localhost:5000`)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/customers` | GET | Paginated customer list (`?page=1&limit=10`) |
| `/api/customers/{id}` | GET | Single customer by ID |

### FastAPI Pipeline (`localhost:8000`)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/ingest` | POST | Fetch all from Flask → upsert into PostgreSQL |
| `/api/customers` | GET | Paginated customers from DB (`?page=1&limit=10`) |
| `/api/customers/{id}` | GET | Single customer from DB |
| `/docs` | GET | Interactive Swagger UI |

---

## Testing

```bash
# 1. Check Flask health
curl http://localhost:5000/api/health

# 2. Get paginated customers from Flask
curl "http://localhost:5000/api/customers?page=1&limit=5"

# 3. Get a single customer from Flask
curl http://localhost:5000/api/customers/CUST001

# 4. Trigger ingestion (Flask → PostgreSQL)
curl -X POST http://localhost:8000/api/ingest

# 5. Query customers from database
curl "http://localhost:8000/api/customers?page=1&limit=5"

# 6. Get single customer from database
curl http://localhost:8000/api/customers/CUST001
```

---

## Project Structure

```
project-root/
├── docker-compose.yml
├── README.md
├── mock-server/
│   ├── app.py
│   ├── data/
│   │   └── customers.json        # 22 customer records
│   ├── Dockerfile
│   └── requirements.txt
└── pipeline-service/
    ├── main.py                   # FastAPI app
    ├── database.py               # SQLAlchemy engine & session
    ├── models/
    │   └── customer.py           # Customer ORM model
    ├── services/
    │   └── ingestion.py          # Fetch + upsert logic
    ├── Dockerfile
    └── requirements.txt
```

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql://postgres:password@postgres:5432/customer_db` | PostgreSQL connection string |
| `FLASK_BASE_URL` | `http://mock-server:5000` | Flask mock-server base URL |

---

## Stopping Services

```bash
docker-compose down          # Stop containers
docker-compose down -v       # Stop + remove volumes (deletes DB data)
```
