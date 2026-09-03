import asyncio
import sqlite3
from app.database.session import engine
from app.database.base import Base
import app.models  # load all models into Base metadata

def sync_sqlite_columns():
    try:
        conn = sqlite3.connect("salaryfund.db")
        cur = conn.cursor()

        def add_col_if_missing(table, col, col_type):
            cur.execute(f"PRAGMA table_info({table})")
            cols = [r[1] for r in cur.fetchall()]
            if col not in cols:
                cur.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_type}")
                print(f"Added {col} to {table}")

        add_col_if_missing("loan_applications", "hr_decision", "VARCHAR(32)")
        add_col_if_missing("loan_applications", "hr_decision_at", "DATETIME")
        add_col_if_missing("loan_applications", "hr_decision_by", "CHAR(32)")
        add_col_if_missing("loan_applications", "hr_rejection_reason", "VARCHAR(500)")
        add_col_if_missing("loan_applications", "employee_acceptance_status", "VARCHAR(32)")
        add_col_if_missing("loan_applications", "employee_accepted_at", "DATETIME")
        add_col_if_missing("loan_applications", "accepted_offer_version", "INTEGER")
        add_col_if_missing("loan_applications", "accepted_terms_snapshot", "TEXT")
        add_col_if_missing("loan_applications", "payroll_status", "VARCHAR(32) DEFAULT 'NOT_STARTED'")
        add_col_if_missing("loan_applications", "payroll_reference_id", "VARCHAR(128)")
        add_col_if_missing("loan_applications", "payroll_setup_at", "DATETIME")
        add_col_if_missing("loan_applications", "payroll_error", "VARCHAR(500)")
        add_col_if_missing("loan_applications", "disbursement_status", "VARCHAR(32) DEFAULT 'PENDING'")
        add_col_if_missing("loan_applications", "disbursement_amount", "NUMERIC(12, 2)")
        add_col_if_missing("loan_applications", "disbursement_reference_id", "VARCHAR(128)")
        add_col_if_missing("loan_applications", "disbursed_at", "DATETIME")
        add_col_if_missing("loan_applications", "disbursement_error", "VARCHAR(500)")

        add_col_if_missing("lender_offers", "offer_version", "INTEGER DEFAULT 1")
        add_col_if_missing("offer_acceptances", "offer_version", "INTEGER DEFAULT 1")
        add_col_if_missing("offer_acceptances", "terms_snapshot", "TEXT")

        conn.commit()
        conn.close()
        print("SQLite columns checked and updated.")
    except Exception as e:
        print(f"Column sync info: {e}")

async def init_db():
    sync_sqlite_columns()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Database tables created/updated successfully.")

if __name__ == "__main__":
    asyncio.run(init_db())
