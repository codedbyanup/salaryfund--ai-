"""
Reset failed_login_attempts and locked_until for all users so they can log in.
This is needed because our test attempts locked the employee account.
"""
import sqlite3

conn = sqlite3.connect('salaryfund.db')
cur = conn.cursor()

# Reset all locked users
cur.execute("UPDATE users SET failed_login_attempts=0, locked_until=NULL WHERE failed_login_attempts > 0 OR locked_until IS NOT NULL")
rows_affected = cur.rowcount
conn.commit()
conn.close()

print(f"Reset lockout for {rows_affected} user(s).")
