import urllib.request
import json

BASE_URL = "http://localhost:8000/api/v1"

def login(email, password="Password@123"):
    url = f"{BASE_URL}/auth/login"
    payload = json.dumps({"email": email, "password": password}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    res = urllib.request.urlopen(req)
    data = json.loads(res.read().decode("utf-8"))
    return data["access_token"]

def make_req(url, method="GET", body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode("utf-8") if body else None
    req = urllib.request.Request(f"{BASE_URL}{url}", data=data, headers=headers, method=method)
    try:
        res = urllib.request.urlopen(req)
        return json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8")
        print(f"HTTP ERROR {e.code}: {err_body}")
        raise e


def run_workflow_test():
    print("=== STARTING END-TO-END WORKFLOW TEST ===")

    # 1. Login Employee
    emp_token = login("john.doe@acme.com")
    print("1. Employee Login: SUCCESS")

    # Get loan type
    types = make_req("/loans/types", token=emp_token)
    loan_type_id = str(types[0]["id"])

    # Get existing applications or submit a new one
    my_apps = make_req("/loans/applications/me", token=emp_token)
    pending_app = next((a for a in my_apps if a.get("status") in ["SUBMITTED", "PENDING_LENDER_REVIEW", "PENDING"]), None)

    if pending_app:
        app_id = pending_app["id"]
        print(f"2. Using Existing Active Application: ID={app_id}, Status={pending_app.get('status')}")
    else:
        # Submit application
        app_res = make_req(
            "/loans/applications",
            method="POST",
            body={
                "loan_type_id": loan_type_id,
                "requested_amount": 30000.0,
                "requested_tenure_months": 3,
                "purpose": "Medical & Salary Financing Test",
            },
            token=emp_token,
        )
        app_id = app_res["id"]
        print(f"2. Employee Request Created: ID={app_id}, Status={app_res.get('status')}")


    # 2. Login Employer & Forward to Lender
    emp_admin_token = login("hr@acme.com")
    print("3. Employer Admin Login: SUCCESS")

    fwd_res = make_req(f"/loans/applications/{app_id}/forward", method="POST", body={}, token=emp_admin_token)
    print(f"4. Employer Forwarded Request to Lender: Status={fwd_res.get('status')}")

    # 3. Login Lender & Create Interest Rate Offer
    lender_token = login("lender@salaryfund.ai")
    print("5. Lender Login: SUCCESS")

    offer_res = make_req(
        f"/loans/applications/{app_id}/offers",
        method="POST",
        body={
            "offered_amount": 30000.0,
            "annual_interest_rate_pct": 12.0,
            "tenure_months": 3,
            "processing_fee": 300.0,
            "other_charges": 0.0,
            "repayment_frequency": "MONTHLY",
            "expiry_days": 14,
            "terms_and_conditions": "Approved at 12% p.a. repayment via monthly mandate.",
        },
        token=lender_token,
    )

    offer_id = offer_res["id"]
    print(f"6. Lender Interest Offer Created: OfferID={offer_id}, EMI={offer_res.get('monthly_emi')}, Status={offer_res.get('status')}")

    # 4. Employee Views & Accepts Offer
    my_offers = make_req("/loans/offers/me", token=emp_token)
    print(f"7. Employee Retrieved Offers: Total={len(my_offers)}")

    accept_res = make_req(f"/loans/offers/{offer_id}/accept", method="POST", token=emp_token)
    print(f"8. Employee Accepted Offer: Res={accept_res}")

    # 5. Check Repayment Schedule
    loan_id = accept_res["loan_id"]
    schedule = make_req(f"/loans/{loan_id}/repayment-schedule", token=emp_token)
    print(f"9. Generated Repayment Schedule: Total Installments={len(schedule)}")
    for emi in schedule[:2]:
        print(f"   - Installment #{emi['installment_number']} due {emi['due_date']}: Amount={emi['emi_amount']} Status={emi['status']}")

    print("=== END-TO-END WORKFLOW TEST COMPLETED SUCCESSFULLY ===")

if __name__ == "__main__":
    run_workflow_test()
