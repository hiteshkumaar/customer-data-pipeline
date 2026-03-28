from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from contextlib import asynccontextmanager

from database import get_db, init_db
from models.customer import Customer
from services.ingestion import run_ingestion_pipeline


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure tables exist
    init_db()
    yield


app = FastAPI(
    title="Customer Data Pipeline",
    description="FastAPI service that ingests customer data from the Flask mock-server into PostgreSQL.",
    version="1.0.0",
    lifespan=lifespan,
)


# --------------------------------------------------------------------------- #
# Health check                                                                 #
# --------------------------------------------------------------------------- #

@app.get("/api/health")
def health():
    return {"status": "healthy", "service": "pipeline-service"}


# --------------------------------------------------------------------------- #
# Ingest endpoint                                                              #
# --------------------------------------------------------------------------- #

@app.post("/api/ingest")
def ingest(db: Session = Depends(get_db)):
    """
    Fetch all customer records from the Flask mock-server (handles pagination
    automatically) and upsert them into PostgreSQL.
    """
    try:
        records_processed = run_ingestion_pipeline(db)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Ingestion failed: {exc}") from exc

    return {"status": "success", "records_processed": records_processed}


# --------------------------------------------------------------------------- #
# Customer endpoints                                                           #
# --------------------------------------------------------------------------- #

@app.get("/api/customers")
def list_customers(
    page: int = Query(default=1, ge=1, description="Page number (1-indexed)"),
    limit: int = Query(default=10, ge=1, le=100, description="Records per page"),
    db: Session = Depends(get_db),
):
    """Return a paginated list of customers from the database."""
    total = db.query(Customer).count()
    offset = (page - 1) * limit
    customers = db.query(Customer).offset(offset).limit(limit).all()

    return {
        "data": [c.to_dict() for c in customers],
        "total": total,
        "page": page,
        "limit": limit,
    }


@app.get("/api/customers/{customer_id}")
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    """Return a single customer by ID, or 404 if not found."""
    customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail=f"Customer '{customer_id}' not found")
    return customer.to_dict()
