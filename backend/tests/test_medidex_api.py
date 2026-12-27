import use_test_database  # noqa: F401  (must come first)
import sys
import os
import sqlite3
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def run_tests():
    passed = 0
    total = 0

    def check(name, condition, extra=""):
        nonlocal passed, total
        total += 1
        if condition:
            passed += 1
            print(f"  [PASS] {name} {extra}")
        else:
            print(f"  [FAIL] {name} {extra}")

    print("=== MEDIDEX TEST SUITE ===")

    # Test 12: Verify reading authoritative DB of ~1100 records
    res = client.get("/api/medicines?limit=1")
    check("12. Verify DB Total Count is ~1100", res.status_code == 200 and res.json().get("total") == 1065, f"Total: {res.json().get('total')}")

    # Test 1: Search by exact brand name
    res = client.get("/api/medicines?search=Dolo")
    data = res.json()
    has_dolo = any(m["brand_name"].lower() == "dolo" for m in data.get("medicines", []))
    check("1. Search by exact brand name ('Dolo')", res.status_code == 200 and has_dolo, f"Matches: {data.get('total')}")

    # Test 2: Search by partial brand name
    res = client.get("/api/medicines?search=croc")
    data = res.json()
    has_crocin = any("crocin" in m["brand_name"].lower() or "crocin" in m["product_name"].lower() for m in data.get("medicines", []))
    check("2. Search by partial brand name ('croc')", res.status_code == 200 and has_crocin, f"Matches: {data.get('total')}")

    # Test 3: Search by generic composition
    res = client.get("/api/medicines?search=Paracetamol")
    data = res.json()
    has_paracetamol = any("paracetamol" in m["generic_composition"].lower() for m in data.get("medicines", []))
    check("3. Search by generic composition ('Paracetamol')", res.status_code == 200 and has_paracetamol, f"Matches: {data.get('total')}")

    # Test 4: Search by product name
    res = client.get("/api/medicines?search=Dolo 650")
    data = res.json()
    first_match = data.get("medicines", [])[0] if data.get("medicines") else {}
    check("4. Search by product name ('Dolo 650')", res.status_code == 200 and first_match.get("product_name") == "Dolo 650")

    # Test 5: Case-insensitive search
    res1 = client.get("/api/medicines?search=amlodipine")
    res2 = client.get("/api/medicines?search=AMLoDiPiNe")
    check("5. Case-insensitive search ('amlodipine' vs 'AMLoDiPiNe')", res1.status_code == 200 and res1.json().get("total") == res2.json().get("total"), f"Count: {res1.json().get('total')}")

    # Test 6: No-result search
    res = client.get("/api/medicines?search=XYZNONEXISTENTMEDICINE123")
    data = res.json()
    check("6. No-result search", res.status_code == 200 and data.get("total") == 0 and len(data.get("medicines")) == 0)

    # Test 7: Pagination
    res_p1 = client.get("/api/medicines?page=1&limit=10")
    res_p2 = client.get("/api/medicines?page=2&limit=10")
    d1 = res_p1.json()
    d2 = res_p2.json()
    p1_ids = [m["medicine_id"] for m in d1.get("medicines", [])]
    p2_ids = [m["medicine_id"] for m in d2.get("medicines", [])]
    check("7. Pagination (Page 1 vs Page 2)", len(d1.get("medicines")) == 10 and len(d2.get("medicines")) == 10 and not set(p1_ids).intersection(set(p2_ids)), f"Page 1: {p1_ids[:2]}... Page 2: {p2_ids[:2]}...")

    # Test 8: Medicine detail lookup
    res = client.get("/api/medicines/AYUVA-000001")
    detail = res.json()
    expected_fields = ["medicine_id", "brand_name", "product_name", "generic_composition", "manufacturer", "dosage_form"]
    has_fields = all(f in detail for f in expected_fields)
    check("8. Medicine detail lookup ('AYUVA-000001')", res.status_code == 200 and detail.get("medicine_id") == "AYUVA-000001" and has_fields, f"Brand: {detail.get('brand_name')}, Product: {detail.get('product_name')}")

    # Test 9: Invalid medicine ID lookup (404)
    res = client.get("/api/medicines/AYUVA-999999")
    check("9. Invalid medicine ID lookup returns 404", res.status_code == 404)

    # Test 10: Input validation (extreme page/limit)
    res_bad_page = client.get("/api/medicines?page=0")
    res_bad_limit = client.get("/api/medicines?limit=500")
    check("10. API Query validation (page < 1 & limit > 100 rejected)", res_bad_page.status_code == 422 and res_bad_limit.status_code == 422)

    print(f"\nResult: {passed}/{total} tests passed.")
    if passed != total:
        sys.exit(1)

if __name__ == "__main__":
    run_tests()
