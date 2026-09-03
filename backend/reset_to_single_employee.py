"""
Database Reset Script:
Clears all old application/loan/audit data and creates a pristine, minimal dataset
with exactly ONE employee (John Doe), ONE employer (Acme Tech / hr@acme.com),
and ONE lender (SalaryFund Capital NBFC / lender@salaryfund.ai) for clean end-to-end testing.
"""
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
import sqlite3

from app.security.password import hash_password

def reset_and_seed_single_employee():
    conn = sqlite3.connect("salaryfund.db")
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = OFF")

    tables_to_clear = [
        "transactions",
        "emis",
        "loans",
        "offer_acceptances",
        "lender_offers",
        "loan_applications",
        "fraud_alerts",
        "ai_predictions",
        "audit_logs",
        "notifications",
        "payment_mandates",
        "career_credit_scores",
        "financial_wellness_records",
        "kyc_records",
        "documents",
        "payrolls",
        "otps",
        "refresh_tokens",
        "user_roles",
        "employees",
        "departments",
        "employers",
        "interest_rates",
        "loan_policies",
        "lenders",
        "loan_types",
        "users",
        "role_permissions",
        "permissions",
        "roles",
    ]

    print("Clearing tables...")
    for tbl in tables_to_clear:
        try:
            cur.execute(f"DELETE FROM {tbl}")
        except Exception as e:
            print(f"  Note on {tbl}: {e}")

    now_iso = datetime.now(timezone.utc).isoformat()
    today_iso = date.today().isoformat()
    password_hash = hash_password("Password@123")

    print("\nSeeding base roles...")
    roles = [
        ("PLATFORM_ADMIN", "Full system administrator"),
        ("EMPLOYER_ADMIN", "Corporate HR and payroll manager"),
        ("EMPLOYEE", "Salaried corporate employee borrower"),
        ("LENDER", "NBFC / Institutional lending partner"),
        ("SUPPORT", "Customer support specialist"),
    ]
    role_map = {}
    for r_name, r_desc in roles:
        r_id = uuid.uuid4().hex
        cur.execute(
            "INSERT INTO roles (id, name, description, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (r_id, r_name, r_desc, now_iso, now_iso),
        )
        role_map[r_name] = r_id

    print("Seeding standard loan types...")
    loan_types = [
        ("SALARY_ADVANCE", "Salary Advance Flexi", "Short term salary advance up to 50% net pay", 5000.0, 50000.0, 1, 3),
        ("PERSONAL_LOAN", "Personal Loan", "Multi-month general personal advance", 10000.0, 300000.0, 3, 24),
        ("EMERGENCY_LOAN", "Emergency Medical Loan", "Instant low-rate advance for medical needs", 5000.0, 100000.0, 1, 12),
        ("EDUCATION_LOAN", "Skill & Education Loan", "Upskilling and certifications loan", 10000.0, 200000.0, 3, 18),
    ]
    for code, name, desc, min_a, max_a, min_t, max_t in loan_types:
        lt_id = uuid.uuid4().hex
        cur.execute(
            """INSERT INTO loan_types 
               (id, code, name, description, min_amount, max_amount, min_tenure_months, max_tenure_months, requires_collateral, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)""",
            (lt_id, code, name, desc, min_a, max_a, min_t, max_t, now_iso, now_iso),
        )

    print("Seeding users...")
    # 1. Employer HR User
    hr_user_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO users (id, email, phone_number, hashed_password, user_type, is_active, is_email_verified, is_phone_verified, mfa_enabled, failed_login_attempts, created_at, updated_at)
           VALUES (?, 'hr@acme.com', '+919876500001', ?, 'EMPLOYER_ADMIN', 1, 1, 1, 0, 0, ?, ?)""",
        (hr_user_id, password_hash, now_iso, now_iso),
    )
    cur.execute("INSERT INTO user_roles (user_id, role_id) VALUES (?, ?)", (hr_user_id, role_map["EMPLOYER_ADMIN"]))

    # 1b. Employer Entity
    employer_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO employers (id, admin_user_id, legal_name, trade_name, registration_number, gstin, industry, status, payroll_cycle_day, max_salary_advance_pct, city, state, country, created_at, updated_at)
           VALUES (?, ?, 'Acme Technologies Pvt Ltd', 'Acme Tech', 'U72200MH2021PTC123456', '27AABCU9603R1ZM', 'Information Technology', 'ACTIVE', 1, 50.0, 'Mumbai', 'Maharashtra', 'India', ?, ?)""",
        (employer_id, hr_user_id, now_iso, now_iso),
    )

    # Department
    dept_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO departments (id, employer_id, name, cost_center_code, created_at, updated_at)
           VALUES (?, ?, 'Engineering & Product', 'CC-ENG-01', ?, ?)""",
        (dept_id, employer_id, now_iso, now_iso),
    )

    # 2. Single Employee User (John Doe)
    emp_user_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO users (id, email, phone_number, hashed_password, user_type, is_active, is_email_verified, is_phone_verified, mfa_enabled, failed_login_attempts, created_at, updated_at)
           VALUES (?, 'john.doe@acme.com', '+919876500002', ?, 'EMPLOYEE', 1, 1, 1, 0, 0, ?, ?)""",
        (emp_user_id, password_hash, now_iso, now_iso),
    )
    cur.execute("INSERT INTO user_roles (user_id, role_id) VALUES (?, ?)", (emp_user_id, role_map["EMPLOYEE"]))

    # 2b. Employee Profile
    employee_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO employees 
           (id, user_id, employer_id, department_id, employee_code, full_name, designation, date_of_joining, date_of_birth, employment_status, ifsc_code, monthly_gross_salary, monthly_net_salary, is_kyc_verified, created_at, updated_at)
           VALUES (?, ?, ?, ?, 'EMP001', 'John Doe', 'Senior Software Engineer', '2022-03-01', '1992-06-15', 'ACTIVE', 'HDFC0001234', 105000.0, 85000.0, 1, ?, ?)""",
        (employee_id, emp_user_id, employer_id, dept_id, now_iso, now_iso),
    )

    # Initial Career Credit Score for John Doe (745 / Tier 1 Good)
    score_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO career_credit_scores
           (id, employee_id, score, employment_stability_score, salary_growth_score, attendance_score, promotion_score, performance_score, repayment_behavior_score, band, computed_at, created_at, updated_at)
           VALUES (?, ?, 745, 85.0, 78.0, 95.0, 70.0, 88.0, 80.0, 'GOOD', ?, ?, ?)""",
        (score_id, employee_id, now_iso, now_iso, now_iso),
    )

    # Initial Financial Wellness for John Doe
    wellness_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO financial_wellness_records
           (id, employee_id, debt_to_income_ratio, savings_ratio, emi_burden_ratio, loan_utilization_ratio, emergency_reserve_months, wellness_score, wellness_band, computed_at, created_at, updated_at)
           VALUES (?, ?, 0.15, 0.32, 0.0, 0.0, 4.5, 82.5, 'EXCELLENT', ?, ?, ?)""",
        (wellness_id, employee_id, now_iso, now_iso, now_iso),
    )

    # 3. Lender NBFC User & Entity
    lender_user_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO users (id, email, phone_number, hashed_password, user_type, is_active, is_email_verified, is_phone_verified, mfa_enabled, failed_login_attempts, created_at, updated_at)
           VALUES (?, 'lender@salaryfund.ai', '+919876500003', ?, 'LENDER', 1, 1, 1, 0, 0, ?, ?)""",
        (lender_user_id, password_hash, now_iso, now_iso),
    )
    cur.execute("INSERT INTO user_roles (user_id, role_id) VALUES (?, ?)", (lender_user_id, role_map["LENDER"]))

    lender_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO lenders (id, name, license_number, contact_email, is_active, max_exposure_limit, created_at, updated_at)
           VALUES (?, 'SalaryFund Capital NBFC', 'NBFC-RBI-CORP-2024-001', 'compliance@salaryfund.ai', 1, 50000000.0, ?, ?)""",
        (lender_id, now_iso, now_iso),
    )

    # 4. Platform Admin User
    admin_user_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO users (id, email, phone_number, hashed_password, user_type, is_active, is_email_verified, is_phone_verified, mfa_enabled, failed_login_attempts, created_at, updated_at)
           VALUES (?, 'admin@salaryfund.ai', '+919876500000', ?, 'PLATFORM_ADMIN', 1, 1, 1, 0, 0, ?, ?)""",
        (admin_user_id, password_hash, now_iso, now_iso),
    )
    cur.execute("INSERT INTO user_roles (user_id, role_id) VALUES (?, ?)", (admin_user_id, role_map["PLATFORM_ADMIN"]))

    cur.execute("PRAGMA foreign_keys = ON")
    conn.commit()
    conn.close()

    print("\n========================================================")
    print("DATABASE RESET COMPLETE: PRISTINE SINGLE EMPLOYEE DATASET")
    print("========================================================")
    print("1. EMPLOYEE:       john.doe@acme.com     | Password@123")
    print("   Name:           John Doe (EMP001)")
    print("   Monthly Net:    Rs 85,000.00")
    print("   Career Score:   745 (Prime)")
    print("   Active Loans:   0 (Clean Slate)")
    print("   Applications:   0 (Clean Slate)")
    print("--------------------------------------------------------")
    print("2. EMPLOYER HR:    hr@acme.com           | Password@123")
    print("   Company:        Acme Technologies Pvt Ltd")
    print("--------------------------------------------------------")
    print("3. LENDER NBFC:    lender@salaryfund.ai  | Password@123")
    print("   Institution:    SalaryFund Capital NBFC")
    print("--------------------------------------------------------")
    print("4. PLATFORM ADMIN: admin@salaryfund.ai   | Password@123")
    print("========================================================")

if __name__ == "__main__":
    reset_and_seed_single_employee()
