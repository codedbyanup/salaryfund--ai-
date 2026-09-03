import sqlite3

conn = sqlite3.connect("salaryfund.db")
cur = conn.cursor()

print("--- USERS ---")
cur.execute("SELECT id, email, user_type FROM users WHERE email LIKE '%employer%' OR email LIKE '%hr%' OR email LIKE '%acme%' OR email LIKE '%john%'")
for r in cur.fetchall():
    print(r)

print("\n--- EMPLOYERS ---")
cur.execute("SELECT e.id, e.legal_name, e.admin_user_id, u.email FROM employers e LEFT JOIN users u ON e.admin_user_id = u.id")
for r in cur.fetchall():
    print(r)

print("\n--- EMPLOYEES ---")
cur.execute("SELECT emp.id, emp.full_name, emp.employee_code, emp.employer_id, u.email FROM employees emp LEFT JOIN users u ON emp.user_id = u.id")
for r in cur.fetchall():
    print(r)

print("\n--- MANDATES ---")
cur.execute("SELECT id, mandate_reference_id, application_id, employee_id, employer_id, monthly_emi_amount, status, is_signed_by_employee, is_verified_by_employer FROM payroll_deduction_mandates")
for r in cur.fetchall():
    print(r)

print("\n--- LOAN APPLICATIONS ---")
cur.execute("SELECT la.id, la.requested_amount, la.status, emp.full_name, emp.employer_id FROM loan_applications la JOIN employees emp ON la.employee_id = emp.id")
for r in cur.fetchall():
    print(r)

conn.close()
