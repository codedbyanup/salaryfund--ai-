import sqlite3

conn = sqlite3.connect('salaryfund.db')
cur = conn.cursor()

# List all tables
cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
tables = [r[0] for r in cur.fetchall()]
print("TABLES:", tables)

# Check users
cur.execute("SELECT id, email, user_type, is_active FROM users LIMIT 20")
print("\nUSERS:")
for row in cur.fetchall():
    print(" ", row)

# Check roles
cur.execute("SELECT id, name FROM roles")
print("\nROLES:")
for row in cur.fetchall():
    print(" ", row)

# Check user_roles
cur.execute("SELECT ur.user_id, u.email, r.name FROM user_roles ur JOIN users u ON ur.user_id=u.id JOIN roles r ON ur.role_id=r.id")
print("\nUSER_ROLES:")
for row in cur.fetchall():
    print(" ", row)

# Check employees
cur.execute("SELECT id, user_id, employee_code, full_name, employer_id FROM employees LIMIT 10")
print("\nEMPLOYEES:")
for row in cur.fetchall():
    print(" ", row)

# Check loan_applications
cur.execute("SELECT id, employee_id, status, requested_amount FROM loan_applications LIMIT 10")
print("\nLOAN_APPLICATIONS:")
for row in cur.fetchall():
    print(" ", row)

# Check loan_types
cur.execute("SELECT id, code, name, min_amount, max_amount FROM loan_types")
print("\nLOAN_TYPES:")
for row in cur.fetchall():
    print(" ", row)

conn.close()
