import sqlite3

conn = sqlite3.connect('salaryfund.db')
cur = conn.cursor()

# Get hashed passwords to understand password format
cur.execute("SELECT email, hashed_password, user_type FROM users")
print("USER PASSWORDS:")
for row in cur.fetchall():
    print(f"  email={row[0]}, hash_prefix={row[1][:20]}..., type={row[2]}")

conn.close()

# Try to verify what password hashes to
import sys
sys.path.insert(0, '.')
from app.security.password import verify_password, hash_password

test_passwords = ["Test1234!", "Password1!", "Admin123!", "Salaryfund1!", "Hello@123", "john.doe"]
email = "john.doe@acme.com"

# get the real hash
conn = sqlite3.connect('salaryfund.db')
cur = conn.cursor()
cur.execute("SELECT hashed_password FROM users WHERE email=?", (email,))
row = cur.fetchone()
if row:
    real_hash = row[0]
    print(f"\nHash for {email}: {real_hash[:30]}...")
    print("\nTrying passwords:")
    for pwd in test_passwords:
        result = verify_password(pwd, real_hash)
        print(f"  {pwd!r} -> {result}")
conn.close()
