import uuid
from datetime import date, datetime, timezone, timedelta
from decimal import Decimal
import sqlite3

from app.security.password import hash_password

def seed_complete_demo():
    conn = sqlite3.connect("salaryfund.db")
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = OFF")

    tables_to_clear = [
        "transactions",
        "emis",
        "loans",
        "payroll_deduction_mandates",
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

    print("Cleaning tables...")
    for tbl in tables_to_clear:
        try:
            cur.execute(f"DELETE FROM {tbl}")
        except Exception as e:
            print(f"  Note on {tbl}: {e}")

    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()
    yesterday_iso = (now - timedelta(days=1)).isoformat()
    today_iso = date.today().isoformat()
    pwd_hash = hash_password("Password@123")

    # 1. Base Roles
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

    # 2. Loan Types
    loan_types = [
        ("SALARY_ADVANCE", "Salary Advance Flexi", "Short term salary advance up to 50% net pay", 5000.0, 50000.0, 1, 3),
        ("PERSONAL_LOAN", "Personal Loan", "Multi-month general personal advance", 10000.0, 300000.0, 3, 24),
        ("EMERGENCY_LOAN", "Emergency Medical Loan", "Instant low-rate advance for medical needs", 5000.0, 100000.0, 1, 12),
        ("EDUCATION_LOAN", "Skill & Education Loan", "Upskilling and certifications loan", 10000.0, 200000.0, 3, 18),
    ]
    lt_map = {}
    for code, name, desc, min_a, max_a, min_t, max_t in loan_types:
        lt_id = uuid.uuid4().hex
        lt_map[code] = lt_id
        cur.execute(
            """INSERT INTO loan_types 
               (id, code, name, description, min_amount, max_amount, min_tenure_months, max_tenure_months, requires_collateral, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)""",
            (lt_id, code, name, desc, min_a, max_a, min_t, max_t, now_iso, now_iso),
        )

    # 3. Employer HR Users & Employer Entity
    hr_user_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO users (id, email, phone_number, hashed_password, user_type, is_active, is_email_verified, is_phone_verified, mfa_enabled, failed_login_attempts, created_at, updated_at)
           VALUES (?, 'hr@acme.com', '+919876500001', ?, 'EMPLOYER_ADMIN', 1, 1, 1, 0, 0, ?, ?)""",
        (hr_user_id, pwd_hash, now_iso, now_iso),
    )
    cur.execute("INSERT INTO user_roles (user_id, role_id) VALUES (?, ?)", (hr_user_id, role_map["EMPLOYER_ADMIN"]))

    # Alias user: employer@salaryfund.ai
    hr_alias_user_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO users (id, email, phone_number, hashed_password, user_type, is_active, is_email_verified, is_phone_verified, mfa_enabled, failed_login_attempts, created_at, updated_at)
           VALUES (?, 'employer@salaryfund.ai', '+919876500011', ?, 'EMPLOYER_ADMIN', 1, 1, 1, 0, 0, ?, ?)""",
        (hr_alias_user_id, pwd_hash, now_iso, now_iso),
    )
    cur.execute("INSERT INTO user_roles (user_id, role_id) VALUES (?, ?)", (hr_alias_user_id, role_map["EMPLOYER_ADMIN"]))

    employer_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO employers (id, admin_user_id, legal_name, trade_name, registration_number, gstin, industry, status, payroll_cycle_day, max_salary_advance_pct, city, state, country, created_at, updated_at)
           VALUES (?, ?, 'Acme Technologies Pvt Ltd', 'Acme Tech', 'U72200MH2021PTC123456', '27AABCU9603R1ZM', 'Information Technology', 'ACTIVE', 1, 50.0, 'Mumbai', 'Maharashtra', 'India', ?, ?)""",
        (employer_id, hr_user_id, now_iso, now_iso),
    )

    # Departments
    dept_eng_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO departments (id, employer_id, name, cost_center_code, created_at, updated_at)
           VALUES (?, ?, 'Engineering & Product', 'CC-ENG-01', ?, ?)""",
        (dept_eng_id, employer_id, now_iso, now_iso),
    )

    dept_sales_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO departments (id, employer_id, name, cost_center_code, created_at, updated_at)
           VALUES (?, ?, 'Sales & Growth', 'CC-SALES-02', ?, ?)""",
        (dept_sales_id, employer_id, now_iso, now_iso),
    )

    dept_ops_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO departments (id, employer_id, name, cost_center_code, created_at, updated_at)
           VALUES (?, ?, 'Operations & HR', 'CC-OPS-03', ?, ?)""",
        (dept_ops_id, employer_id, now_iso, now_iso),
    )

    # 4. Lender NBFC
    lender_user_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO users (id, email, phone_number, hashed_password, user_type, is_active, is_email_verified, is_phone_verified, mfa_enabled, failed_login_attempts, created_at, updated_at)
           VALUES (?, 'lender@salaryfund.ai', '+919876500003', ?, 'LENDER', 1, 1, 1, 0, 0, ?, ?)""",
        (lender_user_id, pwd_hash, now_iso, now_iso),
    )
    cur.execute("INSERT INTO user_roles (user_id, role_id) VALUES (?, ?)", (lender_user_id, role_map["LENDER"]))

    lender_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO lenders (id, name, license_number, contact_email, is_active, max_exposure_limit, created_at, updated_at)
           VALUES (?, 'SalaryFund Capital NBFC', 'NBFC-RBI-CORP-2024-001', 'compliance@salaryfund.ai', 1, 50000000.0, ?, ?)""",
        (lender_id, now_iso, now_iso),
    )

    # 5. Admin User
    admin_user_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO users (id, email, phone_number, hashed_password, user_type, is_active, is_email_verified, is_phone_verified, mfa_enabled, failed_login_attempts, created_at, updated_at)
           VALUES (?, 'admin@salaryfund.ai', '+919876500000', ?, 'PLATFORM_ADMIN', 1, 1, 1, 0, 0, ?, ?)""",
        (admin_user_id, pwd_hash, now_iso, now_iso),
    )
    cur.execute("INSERT INTO user_roles (user_id, role_id) VALUES (?, ?)", (admin_user_id, role_map["PLATFORM_ADMIN"]))

    # 6. Employees for Acme Tech
    employee_seeds = [
        ("john.doe@acme.com", "+919876500002", "EMP001", "John Doe", "Senior Software Engineer", dept_eng_id, 105000.0, 85000.0, 765, "EXCELLENT"),
        ("employee@salaryfund.ai", "+919876500022", "EMP002", "Aarav Sharma", "Full Stack Developer", dept_eng_id, 95000.0, 76000.0, 740, "GOOD"),
        ("priya.nair@acme.com", "+919876500004", "EMP003", "Priya Nair", "Product Designer", dept_eng_id, 90000.0, 72000.0, 780, "EXCELLENT"),
        ("rohit.verma@acme.com", "+919876500005", "EMP004", "Rohit Verma", "Account Executive", dept_sales_id, 75000.0, 60000.0, 710, "GOOD"),
        ("sneha.patel@acme.com", "+919876500006", "EMP005", "Sneha Patel", "HR Operations Lead", dept_ops_id, 80000.0, 64000.0, 755, "GOOD"),
    ]

    emp_entities = {}
    for email, phone, code, name, designation, dept_id, gross, net, score, band in employee_seeds:
        u_id = uuid.uuid4().hex
        cur.execute(
            """INSERT INTO users (id, email, phone_number, hashed_password, user_type, is_active, is_email_verified, is_phone_verified, mfa_enabled, failed_login_attempts, created_at, updated_at)
               VALUES (?, ?, ?, ?, 'EMPLOYEE', 1, 1, 1, 0, 0, ?, ?)""",
            (u_id, email, phone, pwd_hash, now_iso, now_iso),
        )
        cur.execute("INSERT INTO user_roles (user_id, role_id) VALUES (?, ?)", (u_id, role_map["EMPLOYEE"]))

        e_id = uuid.uuid4().hex
        emp_entities[code] = (e_id, u_id, name)
        cur.execute(
            """INSERT INTO employees 
               (id, user_id, employer_id, department_id, employee_code, full_name, designation, date_of_joining, date_of_birth, employment_status, ifsc_code, monthly_gross_salary, monthly_net_salary, is_kyc_verified, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, '2022-03-01', '1993-05-12', 'ACTIVE', 'HDFC0001234', ?, ?, 1, ?, ?)""",
            (e_id, u_id, employer_id, dept_id, code, name, designation, gross, net, now_iso, now_iso),
        )

        # Career Score
        cur.execute(
            """INSERT INTO career_credit_scores
               (id, employee_id, score, employment_stability_score, salary_growth_score, attendance_score, promotion_score, performance_score, repayment_behavior_score, band, computed_at, created_at, updated_at)
               VALUES (?, ?, ?, 85.0, 78.0, 95.0, 70.0, 88.0, 80.0, ?, ?, ?, ?)""",
            (uuid.uuid4().hex, e_id, score, band, now_iso, now_iso, now_iso),
        )

        # Financial Wellness
        cur.execute(
            """INSERT INTO financial_wellness_records
               (id, employee_id, debt_to_income_ratio, savings_ratio, emi_burden_ratio, loan_utilization_ratio, emergency_reserve_months, wellness_score, wellness_band, computed_at, created_at, updated_at)
               VALUES (?, ?, 0.15, 0.32, 0.0, 0.0, 4.5, 82.5, 'EXCELLENT', ?, ?, ?)""",
            (uuid.uuid4().hex, e_id, now_iso, now_iso, now_iso),
        )

    # 7. Seed Applications & Mandate States for Live Demo:

    # App 1: John Doe (EMP001) -> PENDING_HR_REVIEW (Shows in HR "Pending Approvals" table)
    john_e_id = emp_entities["EMP001"][0]
    app1_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO loan_applications 
           (id, employee_id, loan_type_id, requested_amount, requested_tenure_months, purpose, status, employee_acceptance_status, payroll_status, disbursement_status, created_at, updated_at)
           VALUES (?, ?, ?, 35000.0, 3, 'Medical emergency expense', 'PENDING_HR_REVIEW', 'PENDING', 'NOT_STARTED', 'PENDING', ?, ?)""",
        (app1_id, john_e_id, lt_map["SALARY_ADVANCE"], now_iso, now_iso),
    )

    # App 2: Priya Nair (EMP003) -> MANDATE_SIGNED (Shows in HR "Payroll Mandates Verification Queue")
    priya_e_id = emp_entities["EMP003"][0]
    app2_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO loan_applications 
           (id, employee_id, loan_type_id, requested_amount, requested_tenure_months, purpose, status, hr_decision, hr_decision_at, hr_decision_by, employee_acceptance_status, accepted_offer_version, payroll_status, disbursement_status, created_at, updated_at)
           VALUES (?, ?, ?, 40000.0, 3, 'Home renovation advance', 'MANDATE_SIGNED', 'APPROVED', ?, ?, 'ACCEPTED', 1, 'MANDATE_SIGNED', 'PENDING', ?, ?)""",
        (app2_id, priya_e_id, lt_map["SALARY_ADVANCE"], yesterday_iso, hr_user_id, yesterday_iso, now_iso),
    )

    offer2_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO lender_offers 
           (id, application_id, lender_id, lender_user_id, offered_amount, annual_interest_rate_pct, tenure_months, processing_fee, monthly_emi, total_repayment_amount, status, offer_version, created_at, updated_at)
           VALUES (?, ?, ?, ?, 40000.0, 12.0, 3, 400.0, 13600.88, 40802.64, 'ACCEPTED', 1, ?, ?)""",
        (offer2_id, app2_id, lender_id, lender_user_id, yesterday_iso, now_iso),
    )

    mandate2_id = uuid.uuid4().hex
    mnd_ref2 = f"MND-SF-{uuid.uuid4().hex[:8].upper()}"
    cur.execute(
        """INSERT INTO payroll_deduction_mandates
           (id, mandate_reference_id, application_id, employee_id, employer_id, lender_id, monthly_emi_amount, tenure_months, total_deduction_amount, status, is_signed_by_employee, employee_signature_name, employee_signed_at, employee_consent_text, is_verified_by_employer, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, 13600.88, 3, 40802.64, 'SIGNED_BY_EMPLOYEE', 1, 'Priya Nair', ?, 'I, Priya Nair, authorize payroll deduction of INR 13,600.88/mo', 0, ?, ?)""",
        (mandate2_id, mnd_ref2, app2_id, priya_e_id, employer_id, lender_id, yesterday_iso, yesterday_iso, now_iso),
    )

    # App 3: Rohit Verma (EMP004) -> MANDATE_VERIFIED / READY_FOR_DISBURSEMENT (Shows in Lender Portfolio as Ready)
    rohit_e_id = emp_entities["EMP004"][0]
    app3_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO loan_applications 
           (id, employee_id, loan_type_id, requested_amount, requested_tenure_months, purpose, status, hr_decision, hr_decision_at, hr_decision_by, employee_acceptance_status, accepted_offer_version, payroll_status, disbursement_status, created_at, updated_at)
           VALUES (?, ?, ?, 25000.0, 2, 'Skill certification fees', 'READY_FOR_DISBURSEMENT', 'APPROVED', ?, ?, 'ACCEPTED', 1, 'ACTIVE', 'PENDING', ?, ?)""",
        (app3_id, rohit_e_id, lt_map["SALARY_ADVANCE"], yesterday_iso, hr_user_id, yesterday_iso, now_iso),
    )

    offer3_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO lender_offers 
           (id, application_id, lender_id, lender_user_id, offered_amount, annual_interest_rate_pct, tenure_months, processing_fee, monthly_emi, total_repayment_amount, status, offer_version, created_at, updated_at)
           VALUES (?, ?, ?, ?, 25000.0, 11.5, 2, 250.0, 12644.50, 25289.00, 'ACCEPTED', 1, ?, ?)""",
        (offer3_id, app3_id, lender_id, lender_user_id, yesterday_iso, now_iso),
    )

    mandate3_id = uuid.uuid4().hex
    mnd_ref3 = f"MND-SF-{uuid.uuid4().hex[:8].upper()}"
    cur.execute(
        """INSERT INTO payroll_deduction_mandates
           (id, mandate_reference_id, application_id, employee_id, employer_id, lender_id, monthly_emi_amount, tenure_months, total_deduction_amount, status, is_signed_by_employee, employee_signature_name, employee_signed_at, employee_consent_text, is_verified_by_employer, employer_verified_by_user_id, employer_verified_at, payroll_system_name, payroll_deduction_code, deduction_start_month, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, 12644.50, 2, 25289.00, 'VERIFIED_BY_EMPLOYER', 1, 'Rohit Verma', ?, 'I, Rohit Verma, authorize payroll deduction', 1, ?, ?, 'Keka HR', 'DED-SF-2026-01', 'Oct 2026', ?, ?)""",
        (mandate3_id, mnd_ref3, app3_id, rohit_e_id, employer_id, lender_id, yesterday_iso, hr_user_id, yesterday_iso, yesterday_iso, now_iso),
    )

    # App 4: Sneha Patel (EMP005) -> DISBURSED (Historical active loan)
    sneha_e_id = emp_entities["EMP005"][0]
    app4_id = uuid.uuid4().hex
    cur.execute(
        """INSERT INTO loan_applications 
           (id, employee_id, loan_type_id, requested_amount, requested_tenure_months, purpose, status, hr_decision, employee_acceptance_status, accepted_offer_version, payroll_status, disbursement_status, disbursement_reference_id, disbursed_at, created_at, updated_at)
           VALUES (?, ?, ?, 30000.0, 3, 'Laptop purchase', 'DISBURSED', 'APPROVED', 'ACCEPTED', 1, 'ACTIVE', 'DISBURSED', 'UTR-IMPS-20260901-001', ?, ?, ?)""",
        (app4_id, sneha_e_id, lt_map["SALARY_ADVANCE"], yesterday_iso, yesterday_iso, now_iso),
    )

    conn.commit()
    conn.close()
    print("Complete Demo Dataset seeded successfully!")

if __name__ == "__main__":
    seed_complete_demo()
