import os
import requests
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert as pg_insert

from models.customer import Customer

FLASK_BASE_URL = os.getenv("FLASK_BASE_URL", "http://mock-server:5000")


def _parse_customer(record: dict) -> dict:
    """Convert raw JSON record to a dict compatible with the Customer model."""
    dob = record.get("date_of_birth")
    created = record.get("created_at")
    balance = record.get("account_balance")

    return {
        "customer_id": record["customer_id"],
        "first_name": record["first_name"],
        "last_name": record["last_name"],
        "email": record["email"],
        "phone": record.get("phone"),
        "address": record.get("address"),
        "date_of_birth": date.fromisoformat(dob) if dob else None,
        "account_balance": Decimal(str(balance)) if balance is not None else None,
        "created_at": datetime.fromisoformat(created) if created else None,
    }


def fetch_all_customers_from_flask() -> list[dict]:
    """
    Fetch every page from the Flask mock-server and return a flat list
    of parsed customer dicts ready to be inserted into PostgreSQL.
    """
    page = 1
    limit = 50
    all_records: list[dict] = []

    while True:
        resp = requests.get(
            f"{FLASK_BASE_URL}/api/customers",
            params={"page": page, "limit": limit},
            timeout=10,
        )
        resp.raise_for_status()
        body = resp.json()

        batch = body.get("data", [])
        if not batch:
            break

        all_records.extend(_parse_customer(r) for r in batch)

        # If we've collected all records, stop
        total = body.get("total", 0)
        if len(all_records) >= total:
            break

        page += 1

    return all_records


def upsert_customers(db: Session, customers: list[dict]) -> int:
    """
    Upsert a list of customer dicts into the database using PostgreSQL's
    INSERT … ON CONFLICT DO UPDATE (true upsert / merge).
    Returns the number of records processed.
    """
    if not customers:
        return 0

    stmt = pg_insert(Customer).values(customers)
    # On conflict (same primary key) update every non-key column
    stmt = stmt.on_conflict_do_update(
        index_elements=["customer_id"],
        set_={
            "first_name": stmt.excluded.first_name,
            "last_name": stmt.excluded.last_name,
            "email": stmt.excluded.email,
            "phone": stmt.excluded.phone,
            "address": stmt.excluded.address,
            "date_of_birth": stmt.excluded.date_of_birth,
            "account_balance": stmt.excluded.account_balance,
            "created_at": stmt.excluded.created_at,
        },
    )
    db.execute(stmt)
    db.commit()
    return len(customers)


def run_ingestion_pipeline(db: Session) -> int:
    """Fetch from Flask and upsert into PostgreSQL. Returns records processed."""
    customers = fetch_all_customers_from_flask()
    return upsert_customers(db, customers)
