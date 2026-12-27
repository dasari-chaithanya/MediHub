import use_test_database  # noqa: F401  (must come first)
import hashlib
import sys
import os
import sqlite3
from datetime import datetime, timedelta
from fastapi.testclient import TestClient

from main import app
from db_manager import get_conn
from auth.service import init_auth_db, get_user_by_session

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

    print("=== AYUVA USER AUTHENTICATION TEST SUITE ===")
    init_auth_db()

    # Clean existing test user data for clean test run
    conn = get_conn()
    conn.execute("DELETE FROM users WHERE email LIKE '%example.com'")
    conn.commit()
    conn.close()
    client.cookies.clear()

    # 1. Valid registration
    res1 = client.post(
        "/api/auth/register",
        json={"name": "Test User", "email": "testuser@example.com", "password": "SecurePassword123!"},
    )
    body1 = res1.json()
    check(
        "1. Valid registration",
        res1.status_code == 200
        and body1.get("status") == "success"
        and "user" in body1
        and body1["user"]["email"] == "testuser@example.com"
        and "password" not in body1["user"]
        and "password_hash" not in body1["user"],
        f"Status: {res1.status_code}",
    )

    # 2. Duplicate email registration (409)
    res2 = client.post(
        "/api/auth/register",
        json={"name": "Duplicate User", "email": "testuser@example.com", "password": "Password123!"},
    )
    check("2. Duplicate email registration rejected (409)", res2.status_code == 409, f"Status: {res2.status_code}")

    # 3. Case-insensitive duplicate email registration (409)
    res3 = client.post(
        "/api/auth/register",
        json={"name": "Case User", "email": "TESTUSER@EXAMPLE.COM", "password": "Password123!"},
    )
    check("3. Case-insensitive duplicate email rejected (409)", res3.status_code == 409, f"Status: {res3.status_code}")

    # 4. Invalid email format rejected (400)
    res4 = client.post(
        "/api/auth/register",
        json={"name": "Invalid Email", "email": "invalid-email-string", "password": "Password123!"},
    )
    check("4. Invalid email format rejected (400)", res4.status_code == 400, f"Status: {res4.status_code}")

    # 5. Empty name or password rejected (400)
    res5 = client.post(
        "/api/auth/register",
        json={"name": "", "email": "valid@example.com", "password": "Password123!"},
    )
    check("5. Empty name rejected (422/400)", res5.status_code in (400, 422))

    # 6. Weak password (< 6 chars) rejected (400)
    res6 = client.post(
        "/api/auth/register",
        json={"name": "Weak Pass", "email": "weak@example.com", "password": "123"},
    )
    check("6. Weak password (< 6 chars) rejected (422/400)", res6.status_code in (400, 422))

    # 7. Verify Argon2id hash format in DB
    conn = get_conn()
    row7 = conn.execute("SELECT password_hash FROM users WHERE email = 'testuser@example.com'").fetchone()
    conn.close()
    check("7. Password hashed with Argon2id ($argon2id$)", row7 and row7[0].startswith("$argon2id$"))

    # 8. Valid login returns cookie and user JSON
    res8 = client.post(
        "/api/auth/login",
        json={"email": "testuser@example.com", "password": "SecurePassword123!"},
    )
    body8 = res8.json()
    has_cookie = "ayuva_session_id" in res8.cookies or "set-cookie" in res8.headers
    check(
        "8. Valid login returns session & cookie",
        res8.status_code == 200 and body8.get("status") == "success" and has_cookie,
        f"Status: {res8.status_code}",
    )

    # 9. Wrong password returns generic 401 error
    res9 = client.post(
        "/api/auth/login",
        json={"email": "testuser@example.com", "password": "WrongPassword123!"},
    )
    check(
        "9. Wrong password returns 401 with generic error",
        res9.status_code == 401 and res9.json().get("detail") == "Invalid email or password.",
    )

    # 10. Unknown email returns generic 401 error
    res10 = client.post(
        "/api/auth/login",
        json={"email": "nonexistent@example.com", "password": "Password123!"},
    )
    check(
        "10. Unknown email returns 401 with generic error",
        res10.status_code == 401 and res10.json().get("detail") == "Invalid email or password.",
    )

    # 11. GET /api/auth/me with valid session cookie
    session_id_8 = res8.cookies.get("ayuva_session_id")
    res11 = client.get("/api/auth/me", cookies={"ayuva_session_id": session_id_8})
    check(
        "11. GET /api/auth/me returns authenticated user",
        res11.status_code == 200 and res11.json().get("email") == "testuser@example.com",
    )

    # 12. GET /api/auth/me without session returns 401
    client.cookies.clear()
    res12 = client.get("/api/auth/me")
    check("12. GET /api/auth/me without session returns 401", res12.status_code == 401)

    # 13. Expired session returns 401
    conn = get_conn()
    past_iso = (datetime.utcnow() - timedelta(days=1)).isoformat() + "Z"
    conn.execute("UPDATE user_sessions SET expires_at = ? WHERE session_id = ?", (past_iso, hashlib.sha256(session_id_8.encode()).hexdigest()))
    conn.commit()
    conn.close()

    res13 = client.get("/api/auth/me", cookies={"ayuva_session_id": session_id_8})
    check("13. Expired session returns 401", res13.status_code == 401)

    # 14. Fresh login & Logout invalidates session
    res_login_fresh = client.post(
        "/api/auth/login",
        json={"email": "testuser@example.com", "password": "SecurePassword123!"},
    )
    fresh_session_id = res_login_fresh.cookies.get("ayuva_session_id")
    res14 = client.post("/api/auth/logout", cookies={"ayuva_session_id": fresh_session_id})
    check("14. POST /api/auth/logout succeeds", res14.status_code == 200)

    # 15. Repeated logout returns 200
    res15 = client.post("/api/auth/logout", cookies={"ayuva_session_id": fresh_session_id})
    check("15. Repeated logout succeeds without crashing", res15.status_code == 200)

    # 16. Subsequent /me returns 401
    res16 = client.get("/api/auth/me", cookies={"ayuva_session_id": fresh_session_id})
    check("16. /api/auth/me returns 401 after logout", res16.status_code == 401)

    # 17. Login again & Profile update (PATCH /api/users/me)
    res_login3 = client.post(
        "/api/auth/login",
        json={"email": "testuser@example.com", "password": "SecurePassword123!"},
    )
    active_session_id = res_login3.cookies.get("ayuva_session_id")

    res17 = client.patch(
        "/api/users/me",
        json={"name": "Updated Test Name"},
        cookies={"ayuva_session_id": active_session_id},
    )
    check(
        "17. Profile update (PATCH /api/users/me) succeeds",
        res17.status_code == 200 and res17.json().get("user", {}).get("name") == "Updated Test Name",
    )

    # 18. Password change (POST /api/users/me/password) with wrong current password fails (400)
    res18 = client.post(
        "/api/users/me/password",
        json={"current_password": "WrongPassword!", "new_password": "NewSecurePassword123!"},
        cookies={"ayuva_session_id": active_session_id},
    )
    check("18. Password change with wrong current password fails (400)", res18.status_code == 400)

    # 19. Password change with valid current password succeeds
    res19 = client.post(
        "/api/users/me/password",
        json={"current_password": "SecurePassword123!", "new_password": "NewSecurePassword123!"},
        cookies={"ayuva_session_id": active_session_id},
    )
    check("19. Valid password change succeeds", res19.status_code == 200)

    # 20. Login with NEW password succeeds
    res20 = client.post(
        "/api/auth/login",
        json={"email": "testuser@example.com", "password": "NewSecurePassword123!"},
    )
    check("20. Login with new password succeeds", res20.status_code == 200)

    # 21. Database integrity check: medicines count remains 1,065
    conn = get_conn()
    med_count = conn.execute("SELECT COUNT(*) FROM medicines").fetchone()[0]
    conn.close()
    check("21. Medicines table count remains exactly 1,065", med_count == 1065, f"Count: {med_count}")

    print(f"\nResult: {passed}/{total} tests passed.")
    if passed != total:
        sys.exit(1)


if __name__ == "__main__":
    run_tests()
