import use_test_database  # noqa: F401  (must come first)
import io
import os
import sys
import sqlite3
from fastapi.testclient import TestClient

from main import app
from services.medicine_recognition import (
    MedicineRecognitionEngine,
    RecognitionEngineResult,
    EngineCandidate,
    set_recognition_engine,
    PlaceholderRecognitionEngine,
    get_recognition_engine,
)
from db_manager import get_conn

client = TestClient(app)


class MockSuccessEngine(MedicineRecognitionEngine):
    def __init__(self, candidates):
        self.candidates = candidates
        self.called = False

    def recognize(self, image_bytes: bytes, image_path: str = None) -> RecognitionEngineResult:
        self.called = True
        return RecognitionEngineResult(status="success", candidates=self.candidates)


class MockLowConfidenceEngine(MedicineRecognitionEngine):
    def recognize(self, image_bytes: bytes, image_path: str = None) -> RecognitionEngineResult:
        return RecognitionEngineResult(
            status="low_confidence",
            candidates=[EngineCandidate(medicine_id="AYUVA-000001", confidence=0.45)],
        )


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

    print("=== MEDICINE RECOGNITION BACKEND TEST SUITE ===")

    # Reset to default placeholder engine
    set_recognition_engine(PlaceholderRecognitionEngine())

    # Create dummy PNG image bytes
    dummy_png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"

    # Test 1: Valid image upload accepted (status code 200)
    res = client.post(
        "/api/recognize-medicine",
        files={"file": ("test.png", io.BytesIO(dummy_png), "image/png")},
    )
    check("1. Valid image upload accepted", res.status_code == 200, f"Status: {res.status_code}")

    # Test 2: Unsupported file type is rejected (400)
    res_pdf = client.post(
        "/api/recognize-medicine",
        files={"file": ("document.pdf", io.BytesIO(b"%PDF-1.4 test file"), "application/pdf")},
    )
    res_txt = client.post(
        "/api/recognize-medicine",
        files={"file": ("test.txt", io.BytesIO(b"Hello text file"), "text/plain")},
    )
    check(
        "2. Unsupported file types rejected with 400",
        res_pdf.status_code == 400 and res_txt.status_code == 400,
        f"PDF: {res_pdf.status_code}, TXT: {res_txt.status_code}",
    )

    # Test 3: Oversized file (>10MB) is rejected with 413
    oversized_data = b"0" * (10 * 1024 * 1024 + 1024)  # 10MB + 1KB
    res_large = client.post(
        "/api/recognize-medicine",
        files={"file": ("large.png", io.BytesIO(oversized_data), "image/png")},
    )
    check("3. Oversized file (>10MB) rejected with 413", res_large.status_code == 413, f"Status: {res_large.status_code}")

    # Test 4: Missing file is rejected with 422
    res_missing = client.post("/api/recognize-medicine")
    check("4. Missing file rejected with 422", res_missing.status_code == 422, f"Status: {res_missing.status_code}")

    # Test 5 & 6: Recognition engine interface is called & model_unavailable response handled correctly
    set_recognition_engine(PlaceholderRecognitionEngine())
    res_placeholder = client.post(
        "/api/recognize-medicine",
        files={"file": ("test.jpg", io.BytesIO(dummy_png), "image/jpeg")},
    )
    body = res_placeholder.json()
    check(
        "5 & 6. Default engine called & model_unavailable handled correctly",
        res_placeholder.status_code == 200 and body.get("status") == "model_unavailable" and body.get("candidates") == [],
        f"Status: {body.get('status')}",
    )

    # Test 7: Low-confidence response (< 0.70) handled correctly
    set_recognition_engine(MockLowConfidenceEngine())
    res_low = client.post(
        "/api/recognize-medicine",
        files={"file": ("test.jpg", io.BytesIO(dummy_png), "image/jpeg")},
    )
    body_low = res_low.json()
    check(
        "7. Low-confidence response handled correctly",
        res_low.status_code == 200
        and body_low.get("status") == "low_confidence"
        and len(body_low.get("candidates")) == 1
        and body_low.get("candidates")[0]["confidence"] == 0.45,
        f"Confidence: {body_low.get('candidates', [{}])[0].get('confidence')}",
    )

    # Test 8: Successful candidate IDs resolved against ayuva.db with authoritative metadata
    mock_success = MockSuccessEngine(
        candidates=[
            EngineCandidate(medicine_id="AYUVA-000001", confidence=0.92),
        ]
    )
    set_recognition_engine(mock_success)
    res_succ = client.post(
        "/api/recognize-medicine",
        files={"file": ("test.png", io.BytesIO(dummy_png), "image/png")},
    )
    body_succ = res_succ.json()
    med_meta = body_succ.get("candidates", [{}])[0].get("medicine", {})
    check(
        "8. Candidate IDs resolved against ayuva.db with metadata",
        res_succ.status_code == 200
        and body_succ.get("status") == "success"
        and med_meta.get("medicine_id") == "AYUVA-000001"
        and med_meta.get("brand_name") == "Dolo"
        and med_meta.get("product_name") == "Dolo 650",
        f"Brand: {med_meta.get('brand_name')}, Product: {med_meta.get('product_name')}",
    )

    # Test 9: Unknown medicine IDs returned by the engine are not exposed
    mock_unknown = MockSuccessEngine(
        candidates=[
            EngineCandidate(medicine_id="AYUVA-NONEXISTENT-999", confidence=0.95),
            EngineCandidate(medicine_id="AYUVA-000002", confidence=0.88),
        ]
    )
    set_recognition_engine(mock_unknown)
    res_unknown = client.post(
        "/api/recognize-medicine",
        files={"file": ("test.png", io.BytesIO(dummy_png), "image/png")},
    )
    body_unknown = res_unknown.json()
    returned_ids = [c["medicine_id"] for c in body_unknown.get("candidates", [])]
    check(
        "9. Unknown medicine IDs discarded",
        "AYUVA-NONEXISTENT-999" not in returned_ids and "AYUVA-000002" in returned_ids,
        f"Returned IDs: {returned_ids}",
    )

    # Test 10: Multiple candidates returned in ranked confidence order
    mock_multiple = MockSuccessEngine(
        candidates=[
            EngineCandidate(medicine_id="AYUVA-000002", confidence=0.75),
            EngineCandidate(medicine_id="AYUVA-000001", confidence=0.94),
            EngineCandidate(medicine_id="AYUVA-000003", confidence=0.82),
        ]
    )
    set_recognition_engine(mock_multiple)
    res_multi = client.post(
        "/api/recognize-medicine",
        files={"file": ("test.png", io.BytesIO(dummy_png), "image/png")},
    )
    body_multi = res_multi.json()
    confs = [c["confidence"] for c in body_multi.get("candidates", [])]
    check(
        "10. Multiple candidates returned in ranked confidence order",
        confs == [0.94, 0.82, 0.75],
        f"Confidences: {confs}",
    )

    # Test 11: DB count verification before & after (1,065 records untouched)
    conn = get_conn()
    count = conn.execute("SELECT COUNT(*) FROM medicines").fetchone()[0]
    conn.close()
    check("11. Database count remains exactly 1,065", count == 1065, f"Count: {count}")

    # Test 12: Reset back to placeholder engine
    set_recognition_engine(PlaceholderRecognitionEngine())
    check("12. Clean engine state reset", isinstance(get_recognition_engine(), PlaceholderRecognitionEngine))

    print(f"\nResult: {passed}/{total} tests passed.")
    if passed != total:
        sys.exit(1)


if __name__ == "__main__":
    run_tests()
