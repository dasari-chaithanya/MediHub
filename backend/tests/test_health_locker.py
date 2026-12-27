import use_test_database  # noqa: F401  (must come first)
import unittest
import os
import sqlite3
import io
from fastapi.testclient import TestClient

from main import app
from auth.service import create_user, create_session
from db_manager import get_conn as get_hl_db
from health_locker.service import DB_PATH, STORAGE_DIR, init_health_locker_db

class TestHealthLocker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_health_locker_db()
        cls.client = TestClient(app)
        
        # Create User A
        try:
            cls.user_a = create_user("User Alpha", "user_alpha_hl@example.com", "Password123!")
        except ValueError:
            conn = get_hl_db()
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute("SELECT user_id, name, email FROM users WHERE email = 'user_alpha_hl@example.com'")
            cls.user_a = dict(cur.fetchone())
            conn.close()

        cls.session_a = create_session(cls.user_a["user_id"])

        # Create User B
        try:
            cls.user_b = create_user("User Beta", "user_beta_hl@example.com", "Password123!")
        except ValueError:
            conn = get_hl_db()
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute("SELECT user_id, name, email FROM users WHERE email = 'user_beta_hl@example.com'")
            cls.user_b = dict(cur.fetchone())
            conn.close()

        cls.session_b = create_session(cls.user_b["user_id"])

    def test_01_authenticated_upload_succeeds(self):
        self.client.cookies.set("ayuva_session_id", self.session_a)
        fake_pdf = io.BytesIO(b"%PDF-1.4 Fake PDF Content for Health Locker Test")
        response = self.client.post(
            "/api/health-locker/documents",
            data={
                "title": "Blood Test Report",
                "document_type": "Lab Report"
            },
            files={
                "file": ("blood_test.pdf", fake_pdf, "application/pdf")
            }
        )
        self.assertEqual(response.status_code, 201, response.text)
        data = response.json()
        self.assertEqual(data["title"], "Blood Test Report")
        self.assertEqual(data["document_type"], "Lab Report")
        self.assertEqual(data["mime_type"], "application/pdf")
        self.assertTrue("document_id" in data)
        TestHealthLocker.doc_a_id = data["document_id"]
        print("  [PASS] 1. Authenticated upload succeeds (201)")

    def test_02_unauthenticated_upload_returns_401(self):
        self.client.cookies.clear()
        fake_pdf = io.BytesIO(b"%PDF-1.4 Fake content")
        response = self.client.post(
            "/api/health-locker/documents",
            data={
                "title": "Unauth Test",
                "document_type": "Prescription"
            },
            files={
                "file": ("test.pdf", fake_pdf, "application/pdf")
            }
        )
        self.assertEqual(response.status_code, 401)
        print("  [PASS] 2. Unauthenticated upload returns 401")

    def test_03_document_appears_in_user_document_list(self):
        self.client.cookies.set("ayuva_session_id", self.session_a)
        response = self.client.get("/api/health-locker/documents")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("documents", data)
        doc_ids = [d["document_id"] for d in data["documents"]]
        self.assertIn(TestHealthLocker.doc_a_id, doc_ids)
        print("  [PASS] 3. Document appears in user's document list")

    def test_04_user_can_retrieve_own_document_metadata(self):
        self.client.cookies.set("ayuva_session_id", self.session_a)
        response = self.client.get(f"/api/health-locker/documents/{TestHealthLocker.doc_a_id}")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["document_id"], TestHealthLocker.doc_a_id)
        self.assertEqual(data["title"], "Blood Test Report")
        self.assertNotIn("file_path", data)
        print("  [PASS] 4. User can retrieve own document metadata")

    def test_05_user_can_download_own_document(self):
        self.client.cookies.set("ayuva_session_id", self.session_a)
        response = self.client.get(f"/api/health-locker/documents/{TestHealthLocker.doc_a_id}/download")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"%PDF-1.4 Fake PDF Content", response.content)
        print("  [PASS] 5. User can download own document stream")

    def test_06_user_can_update_own_document_metadata(self):
        self.client.cookies.set("ayuva_session_id", self.session_a)
        response = self.client.patch(
            f"/api/health-locker/documents/{TestHealthLocker.doc_a_id}",
            data={
                "title": "Annual Blood Test Report 2026",
                "document_type": "Medical Report"
            }
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["title"], "Annual Blood Test Report 2026")
        self.assertEqual(data["document_type"], "Medical Report")
        print("  [PASS] 6. User can update own document metadata")

    def test_07_unsupported_file_type_rejected(self):
        self.client.cookies.set("ayuva_session_id", self.session_a)
        fake_txt = io.BytesIO(b"Plain text is not supported")
        response = self.client.post(
            "/api/health-locker/documents",
            data={
                "title": "Text File",
                "document_type": "Other"
            },
            files={
                "file": ("script.exe", fake_txt, "application/octet-stream")
            }
        )
        self.assertEqual(response.status_code, 400)
        print("  [PASS] 7. Unsupported file type rejected (400)")

    def test_08_oversized_file_rejected(self):
        self.client.cookies.set("ayuva_session_id", self.session_a)
        huge_file = io.BytesIO(b"X" * (11 * 1024 * 1024))
        response = self.client.post(
            "/api/health-locker/documents",
            data={
                "title": "Huge File",
                "document_type": "Other"
            },
            files={
                "file": ("huge.pdf", huge_file, "application/pdf")
            }
        )
        self.assertEqual(response.status_code, 400)
        print("  [PASS] 8. Oversized file (>10MB) rejected (400)")

    def test_09_missing_file_rejected(self):
        self.client.cookies.set("ayuva_session_id", self.session_a)
        response = self.client.post(
            "/api/health-locker/documents",
            data={
                "title": "No File Document",
                "document_type": "Prescription"
            }
        )
        self.assertIn(response.status_code, [400, 422])
        print("  [PASS] 9. Missing file rejected (422/400)")

    def test_10_missing_title_rejected(self):
        self.client.cookies.set("ayuva_session_id", self.session_a)
        fake_pdf = io.BytesIO(b"%PDF-1.4 Content")
        response = self.client.post(
            "/api/health-locker/documents",
            data={
                "title": "   ",
                "document_type": "Prescription"
            },
            files={
                "file": ("prescription.pdf", fake_pdf, "application/pdf")
            }
        )
        self.assertEqual(response.status_code, 400)
        print("  [PASS] 10. Missing title rejected (400)")

    def test_11_invalid_document_type_rejected(self):
        self.client.cookies.set("ayuva_session_id", self.session_a)
        fake_pdf = io.BytesIO(b"%PDF-1.4 Content")
        response = self.client.post(
            "/api/health-locker/documents",
            data={
                "title": "Invalid Type Test",
                "document_type": "SuperSecretDoc"
            },
            files={
                "file": ("doc.pdf", fake_pdf, "application/pdf")
            }
        )
        self.assertEqual(response.status_code, 400)
        print("  [PASS] 11. Invalid document type rejected (400)")

    def test_12_user_b_cannot_access_user_a_document(self):
        self.client.cookies.set("ayuva_session_id", self.session_b)
        response = self.client.get(f"/api/health-locker/documents/{TestHealthLocker.doc_a_id}")
        self.assertEqual(response.status_code, 404)

        download_resp = self.client.get(f"/api/health-locker/documents/{TestHealthLocker.doc_a_id}/download")
        self.assertEqual(download_resp.status_code, 404)
        print("  [PASS] 12. User B cannot access User A document (404)")

    def test_13_user_a_list_never_contains_user_b_documents(self):
        self.client.cookies.set("ayuva_session_id", self.session_b)
        fake_jpg = io.BytesIO(b"\xff\xd8\xffFake JPEG Content")
        b_resp = self.client.post(
            "/api/health-locker/documents",
            data={
                "title": "User B Prescription",
                "document_type": "Prescription"
            },
            files={
                "file": ("b_rx.jpg", fake_jpg, "image/jpeg")
            }
        )
        self.assertEqual(b_resp.status_code, 201)
        b_doc_id = b_resp.json()["document_id"]
        TestHealthLocker.doc_b_id = b_doc_id

        self.client.cookies.set("ayuva_session_id", self.session_a)
        a_list = self.client.get("/api/health-locker/documents").json()["documents"]
        a_doc_ids = [d["document_id"] for d in a_list]
        self.assertNotIn(b_doc_id, a_doc_ids)
        print("  [PASS] 13. User A document list never contains User B documents")

    def test_14_user_a_cannot_delete_user_b_document(self):
        self.client.cookies.set("ayuva_session_id", self.session_a)
        del_resp = self.client.delete(f"/api/health-locker/documents/{TestHealthLocker.doc_b_id}")
        self.assertEqual(del_resp.status_code, 404)
        print("  [PASS] 14. User A cannot delete User B document (404)")

    def test_15_user_can_delete_own_document_and_cleanup(self):
        self.client.cookies.set("ayuva_session_id", self.session_a)
        conn = get_hl_db()
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute("SELECT file_path FROM health_documents WHERE document_id = ?", (TestHealthLocker.doc_a_id,))
        row = cur.fetchone()
        file_path = row["file_path"] if row else None
        conn.close()

        self.assertTrue(file_path and os.path.exists(file_path))

        del_resp = self.client.delete(f"/api/health-locker/documents/{TestHealthLocker.doc_a_id}")
        self.assertEqual(del_resp.status_code, 200)

        down_resp = self.client.get(f"/api/health-locker/documents/{TestHealthLocker.doc_a_id}/download")
        self.assertEqual(down_resp.status_code, 404)

        self.assertFalse(os.path.exists(file_path))

        conn = get_hl_db()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM health_documents WHERE document_id = ?", (TestHealthLocker.doc_a_id,))
        cnt = cur.fetchone()[0]
        conn.close()
        self.assertEqual(cnt, 0)
        print("  [PASS] 15. User can delete own document, unlinks file & removes DB record")

    def test_16_medicine_count_remains_exactly_1065(self):
        conn = get_hl_db()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM medicines")
        count = cur.fetchone()[0]
        conn.close()
        self.assertEqual(count, 1065, f"Medicines table modified! Count is {count}, expected 1065")
        print("  [PASS] 16. Medicine database count remains exactly 1,065")

if __name__ == "__main__":
    print("=== HEALTH LOCKER TEST SUITE ===")
    unittest.main()
