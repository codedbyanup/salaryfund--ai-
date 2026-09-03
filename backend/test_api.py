import urllib.request
import json

base = "http://localhost:8000/api/v1"

def post(url, data, headers=None):
    body = json.dumps(data).encode()
    req = urllib.request.Request(url, data=body, method='POST')
    req.add_header('Content-Type', 'application/json')
    if headers:
        for k, v in headers.items():
            req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())

def get(url, token=None):
    req = urllib.request.Request(url)
    if token:
        req.add_header('Authorization', f'Bearer {token}')
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())

print("=== TEST: Employee Login ===")
status, data = post(f"{base}/auth/login", {"email": "john.doe@acme.com", "password": "Test1234!"})
print(f"Status: {status}")
print(f"Data: {json.dumps(data, indent=2)[:500]}")

if status == 200:
    emp_token = data.get('access_token')
    print(f"\n=== TEST: Get /auth/me with employee token ===")
    status2, me = get(f"{base}/auth/me", emp_token)
    print(f"Status: {status2}")
    print(f"Me: {json.dumps(me, indent=2)[:300]}")
    
    print(f"\n=== TEST: Get /loans/applications/employer-pending (as employee) ===")
    status3, loans = get(f"{base}/loans/applications/employer-pending", emp_token)
    print(f"Status: {status3}")
    print(f"Data: {json.dumps(loans, indent=2)[:500]}")
    
    print(f"\n=== TEST: POST /loans/applications (as employee) ===")
    loan_type_id = "e9e21923525142a1893e7a9fe5338d30"
    status4, new_loan = post(
        f"{base}/loans/applications",
        {"loan_type_id": loan_type_id, "requested_amount": 15000, "requested_tenure_months": 3, "purpose": "Test"},
        {"Authorization": f"Bearer {emp_token}"}
    )
    print(f"Status: {status4}")
    print(f"Data: {json.dumps(new_loan, indent=2)[:500]}")
else:
    print("Employee login failed - trying other passwords")
    for pwd in ["password", "Password123!", "admin123", "Test1234", "test123"]:
        s, d = post(f"{base}/auth/login", {"email": "john.doe@acme.com", "password": pwd})
        print(f"  pwd={pwd!r} -> status={s}, msg={d.get('message','')}")
