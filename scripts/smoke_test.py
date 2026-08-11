import httpx

base = "http://127.0.0.1:8765"
r = httpx.get(f"{base}/api/health")
print("health", r.status_code, r.json())
r = httpx.post(f"{base}/api/auth/login-json", json={"username": "director", "password": "director123"})
print("login", r.status_code, r.text[:200])
r.raise_for_status()
token = r.json()["access_token"]
h = {"Authorization": f"Bearer {token}"}
me = httpx.get(f"{base}/api/auth/me", headers=h)
print("me", me.status_code, me.json()["username"], me.json()["role"])
c = httpx.post(
    f"{base}/api/dictionaries/contracts",
    headers=h,
    json={
        "executor": "ООО Исп",
        "customer": "ООО Зак",
        "customer_inn": "7701234567",
        "customer_kpp": "770101001",
        "contract_number": "Д-1",
        "contract_date": "2026-01-15",
        "rate_dt": 5000,
        "rate_extra": 500,
        "broker_processing": True,
        "dt_expenses": 1000,
    },
)
print("contract", c.status_code, c.json().get("id"))
d = httpx.post(
    f"{base}/api/cost/declarant",
    headers=h,
    json={
        "dt_number": "11111111/111111",
        "dt_issue_date": "2026-02-01",
        "customer": "ООО Зак",
        "goods_count": 3,
        "customs_control": "нет",
        "client_manager": "Иванов",
        "declarant_name": "Петров",
        "note": "тест",
    },
)
print("decl", d.status_code, d.json().get("id"))
did = d.json()["id"]
a = httpx.post(
    f"{base}/api/cost/accountant",
    headers=h,
    json={
        "declarant_record_id": did,
        "contract_number": "Д-1",
        "contract_date": "2026-01-15",
        "invoice_number": "С-1",
        "act_number": "А-1",
        "main_sheet_price": 5000,
        "extra_goods_qty": 2,
        "extra_goods_price": 1000,
        "total_rub": 7000,
        "payment_status": "Не оплачен",
        "note": "",
        "tax_dt": 700.50,
        "rebill_lines": [
            {
                "service_name": "Доставка",
                "incoming_invoice": "Вх-1",
                "incoming_amount": "100.00",
                "outgoing_invoice": "Исх-1",
                "outgoing_amount": "150.00",
                "payment_status": "Оплачен",
                "note": "",
                "tax_service": "15.00",
            }
        ],
    },
)
print("acc", a.status_code, a.text[:300])
agg = httpx.get(f"{base}/api/cost/aggregated", headers=h)
print("agg", agg.status_code, len(agg.json()))
users = httpx.post(
    f"{base}/api/users",
    headers=h,
    json={
        "username": "decl1",
        "password": "decl123",
        "full_name": "Декларант Один",
        "role": "declarant",
        "contacts": "",
        "is_active": True,
    },
)
print("user", users.status_code, users.json().get("username") if users.status_code < 400 else users.text)
tree = httpx.get(f"{base}/api/dictionaries/contracts/date-tree", headers=h)
print("tree", tree.status_code, len(tree.json()))
print("OK")
