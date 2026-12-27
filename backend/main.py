"""
Phase 12: FastAPI backend.

Wraps identify_medicine() from local_pill_lookup.py behind a single
/identify endpoint that accepts an uploaded image and returns your
frozen JSON contract:
  status, vision_extraction, identified_product, alternatives, meta, error

Run locally:
    uvicorn main:app --reload --port 8000

Then test with curl (from a second terminal):
    curl -X POST "http://127.0.0.1:8000/identify" -F "file=@your_real_photo.jpg"

Or open http://127.0.0.1:8000/docs for the interactive Swagger UI to upload
a file through the browser instead of curl.
"""
import logging
import threading
import os
import tempfile
import sqlite3
from typing import Literal, Optional

from fastapi import FastAPI, File, UploadFile, HTTPException, Query, Response, Request, Depends
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field

from local_pill_lookup import identify_medicine
from db_manager import get_conn
from services.medicine_recognition import (
    get_recognition_engine,
    CONFIDENCE_THRESHOLD,
    MAX_CANDIDATES,
    MAX_FILE_SIZE_BYTES,
    ALLOWED_EXTENSIONS,
    ALLOWED_MIME_TYPES,
)
from auth.service import (
    init_auth_db,
    create_user,
    authenticate_user,
    create_session,
    hash_old_sessions,
    invalidate_session,
    update_user_profile,
    change_user_password,
)
from auth.dependencies import get_current_user
from auth.rate_limit import (
    check_login_allowed,
    clear_login_failures,
    limit,
    record_login_failure,
)
from assistant.history import init_assistant_db
from assistant.router import router as assistant_router
from cabinet.router import router as cabinet_router
from cabinet.service import init_cabinet_db
from care.places import prepare as prepare_care
from care.router import router as care_router
from medicine_safety.doses import init_dose_log_db
from medicine_safety.router import router as medicine_safety_router
from medicine_safety.store import prepare as prepare_medicine_safety
from reminders.router import router as reminders_router
from reminders.service import init_reminders_db
from health_locker.service import encrypt_existing_files, init_health_locker_db
from health_locker.router import router as health_locker_router
from health_profile.router import router as health_profile_router
from health_profile.service import init_health_profile_db
from emergency.router import router as emergency_router
from wellness.router import router as wellness_router
from wellness.service import init_wellness_db

logger = logging.getLogger("ayuva")

app = FastAPI(title="AYUVA Medicine & MediDex API")

# Initialize authentication and health locker database tables (does NOT touch medicines table)
@app.on_event("startup")
def on_startup():
    init_auth_db()
    hash_old_sessions()
    init_health_locker_db()
    encrypt_existing_files()
    init_reminders_db()
    init_assistant_db()
    init_dose_log_db()
    init_health_profile_db()
    init_wellness_db()
    init_cabinet_db()
    for prepare in (prepare_care, prepare_medicine_safety):  # these take some seconds the first time
        threading.Thread(target=prepare, daemon=True).start()

app.include_router(health_locker_router)
app.include_router(reminders_router)
app.include_router(assistant_router)
app.include_router(care_router)
app.include_router(medicine_safety_router)
app.include_router(health_profile_router)
app.include_router(emergency_router)
app.include_router(wellness_router)
app.include_router(cabinet_router)


def client_address(request: Request) -> str:
    """Behind a reverse proxy, run uvicorn with --proxy-headers so that this is the visitor's address."""
    return request.client.host if request.client else "unknown"



# Configure CORS with credentials support for Next.js frontend
origins = [
    os.getenv("FRONTEND_ORIGIN", "http://localhost:3000"),
    "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic Schemas for Auth
class RegisterSchema(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)

class LoginSchema(BaseModel):
    email: str = Field(..., min_length=1, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)

class ProfileUpdateSchema(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    email: Optional[str] = Field(None, min_length=3, max_length=255)

class PasswordChangeSchema(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=6, max_length=128)


def set_auth_cookie(response: Response, session_id: str) -> None:
    """Set secure HttpOnly authentication cookie."""
    is_secure = os.getenv("COOKIE_SECURE", "false").lower() == "true"
    response.set_cookie(
        key="ayuva_session_id",
        value=session_id,
        httponly=True,
        samesite="lax",
        secure=is_secure,
        max_age=7 * 24 * 3600,  # 7 days
        path="/",
    )


def clear_auth_cookie(response: Response) -> None:
    """Clear authentication cookie."""
    response.delete_cookie(
        key="ayuva_session_id",
        path="/",
        httponly=True,
        samesite="lax",
    )


# -----------------------------------------------------------------------------
# AUTHENTICATION ENDPOINTS
# -----------------------------------------------------------------------------

@app.post("/api/auth/register")
def register_api(req: RegisterSchema, request: Request, response: Response):
    """
    Register a new user account, create an authenticated session,
    and return user details with HttpOnly session cookie.
    """
    limit(f"register:{client_address(request)}", times=20, seconds=3600)
    try:
        user = create_user(name=req.name, email=req.email, password=req.password)
        session_id = create_session(user["user_id"])
        set_auth_cookie(response, session_id)
        return {
            "status": "success",
            "user": user,
        }
    except ValueError as val_err:
        err_msg = str(val_err)
        if "already exists" in err_msg:
            raise HTTPException(status_code=409, detail=err_msg)
        raise HTTPException(status_code=400, detail=err_msg)


@app.post("/api/auth/login")
def login_api(req: LoginSchema, request: Request, response: Response):
    """
    Authenticate user, create a fresh session, and set HttpOnly session cookie.
    Uses generic error to prevent account enumeration.
    """
    address = client_address(request)
    check_login_allowed(req.email, address)
    user = authenticate_user(email=req.email, password=req.password)
    if not user:
        record_login_failure(req.email, address)
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        )
    clear_login_failures(req.email, address)

    session_id = create_session(user["user_id"])
    set_auth_cookie(response, session_id)
    return {
        "status": "success",
        "user": user,
    }


@app.post("/api/auth/logout")
def logout_api(request: Request, response: Response):
    """
    Invalidate session in database and clear authentication cookie.
    """
    session_id = request.cookies.get("ayuva_session_id")
    if not session_id:
        session_id = request.headers.get("X-Session-ID")

    if session_id:
        invalidate_session(session_id)

    clear_auth_cookie(response)
    return {"status": "success", "message": "Successfully logged out."}


@app.get("/api/auth/me")
def get_auth_me(current_user: dict = Depends(get_current_user)):
    """Return currently authenticated user profile."""
    return current_user


@app.get("/api/users/me")
def get_user_profile(current_user: dict = Depends(get_current_user)):
    """Profile lookup endpoint alias."""
    return current_user


@app.patch("/api/users/me")
def update_profile_api(req: ProfileUpdateSchema, current_user: dict = Depends(get_current_user)):
    """Update name and/or email for the currently authenticated user."""
    try:
        updated = update_user_profile(
            user_id=current_user["user_id"],
            name=req.name,
            email=req.email,
        )
        return {"status": "success", "user": updated}
    except ValueError as val_err:
        err_msg = str(val_err)
        if "already exists" in err_msg:
            raise HTTPException(status_code=409, detail=err_msg)
        raise HTTPException(status_code=400, detail=err_msg)


@app.post("/api/users/me/password")
def change_password_api(
    req: PasswordChangeSchema,
    response: Response,
    current_user: dict = Depends(get_current_user),
):
    """
    Change user password after verifying current password.
    Invalidates sessions and sets a fresh session cookie.
    """
    limit(f"password:{current_user['user_id']}", times=10, seconds=900)
    try:
        change_user_password(
            user_id=current_user["user_id"],
            current_password=req.current_password,
            new_password=req.new_password,
        )
        # Create fresh session for current user
        session_id = create_session(current_user["user_id"])
        set_auth_cookie(response, session_id)
        return {"status": "success", "message": "Password successfully updated."}
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))



@app.post("/api/recognize-medicine")
async def recognize_medicine_api(
    file: Optional[UploadFile] = File(None),
    image: Optional[UploadFile] = File(None),
):
    """
    Accept an uploaded medicine image (multipart/form-data), validate it, pass it to
    the MedicineRecognitionEngine abstraction, resolve candidate IDs against ayuva.db,
    and return structured candidate matches with confidence scores.
    """
    upload = file or image
    if upload is None:
        raise HTTPException(status_code=422, detail="No image file provided")

    # 1. Validate file extension and MIME type
    filename = upload.filename or "uploaded_image.jpg"
    ext = os.path.splitext(filename)[1].lower()
    content_type = (upload.content_type or "").lower()

    if ext not in ALLOWED_EXTENSIONS and content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file format. Please upload a JPG, PNG or WEBP image.",
        )

    # 2. Read file in chunks and validate max size (10 MB)
    image_bytes = bytearray()
    chunk_size = 1024 * 1024  # 1MB chunk
    while True:
        chunk = await upload.read(chunk_size)
        if not chunk:
            break
        image_bytes.extend(chunk)
        if len(image_bytes) > MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Image is too large. Please upload an image under 10 MB.",
            )

    if len(image_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # 3. Create temporary file for engine processing
    suffix = ext if ext in ALLOWED_EXTENSIONS else ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(image_bytes)
        tmp_path = tmp.name

    try:
        # 4. Invoke recognition engine
        engine = get_recognition_engine()
        # OCR takes seconds, so it must not block other people's requests.
        engine_result = await run_in_threadpool(
            engine.recognize, image_bytes=bytes(image_bytes), image_path=tmp_path
        )
    except Exception:
        logger.exception("Medicine recognition failed")
        return {
            "status": "processing_error",
            "candidates": [],
        }
    finally:
        # 5. Deterministic temporary file cleanup
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    # 6. Handle engine non-match statuses
    if engine_result.status in ("model_unavailable", "invalid_image", "processing_error", "no_match"):
        return {
            "status": engine_result.status,
            "candidates": [],
        }

    # 7. Database resolution of candidates against authoritative ayuva.db
    conn = get_conn()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    resolved_candidates = []
    try:
        for cand in engine_result.candidates:
            clean_id = (cand.medicine_id or "").strip()
            if not clean_id:
                continue

            cur.execute(
                """
                SELECT medicine_id, brand_name, product_name, generic_composition, manufacturer, dosage_form
                FROM medicines
                WHERE medicine_id = ? COLLATE NOCASE
                """,
                (clean_id,),
            )
            row = cur.fetchone()
            if row:
                resolved_candidates.append(
                    {
                        "medicine_id": row["medicine_id"],
                        "confidence": round(float(cand.confidence), 2),
                        "evidence": cand.evidence,
                        "medicine": {
                            "medicine_id": row["medicine_id"],
                            "brand_name": row["brand_name"] or "",
                            "product_name": row["product_name"] or "",
                            "generic_composition": row["generic_composition"] or "",
                            "manufacturer": row["manufacturer"] or "",
                            "dosage_form": row["dosage_form"] or "",
                        },
                    }
                )
    finally:
        conn.close()

    # 8. Sort by confidence descending and limit
    resolved_candidates.sort(key=lambda x: x["confidence"], reverse=True)
    resolved_candidates = resolved_candidates[:MAX_CANDIDATES]

    # 9. Apply confidence gating
    if not resolved_candidates:
        final_status = "low_confidence" if engine_result.status == "low_confidence" else "no_match"
    elif engine_result.status == "low_confidence" or resolved_candidates[0]["confidence"] < CONFIDENCE_THRESHOLD:
        final_status = "low_confidence"
    else:
        final_status = "success"

    return {
        "status": final_status,
        "candidates": resolved_candidates,
    }



@app.get("/health")
def health():
    """Quick check the server is up and the DB is reachable."""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ayuva.db")
    return {
        "status": "ok",
        "database_found": os.path.exists(db_path),
    }


# Words in a dosage form, for each kind in the MediDex filter. A form with a word of an earlier kind belongs to that one.
FORM_KINDS = {
    "injection": ("inject", "infusion", "syringe"),
    "inhaler": ("inhal", "nebuli", "respule"),
    "drops": ("drop",),
    "skin": ("cream", "topical", "ointment", "lotion", "shampoo", "face wash", "cleanser", "hydrogel"),
    "liquid": ("syrup", "suspension", "liquid", "solution", "emulsion", "mouthwash"),
    "capsule": ("capsule",),
    "tablet": ("tablet",),
}


def form_kind(dosage_form: Optional[str]) -> str:
    """The kind in the MediDex filter that a dosage form belongs to, or "other"."""
    form = (dosage_form or "").lower()
    return next((kind for kind, words in FORM_KINDS.items() if any(word in form for word in words)), "other")


@app.get("/api/medicines")
def search_medicines_api(
    search: Optional[str] = Query(None, description="Search query string"),
    kind: Optional[Literal["tablet", "capsule", "liquid", "drops", "skin", "inhaler", "injection", "other"]] = Query(None),
    page: int = Query(1, ge=1, description="Page number, 1-indexed"),
    limit: int = Query(20, ge=1, le=100, description="Items per page (max 100)"),
):
    """
    Search medicines in the AYUVA database with pagination.
    Searches across brand_name, product_name, generic_composition, and medicine_id.
    Results are ranked with exact and prefix matches first.
    """
    conn = get_conn()
    conn.row_factory = sqlite3.Row
    conn.create_function("form_kind", 1, form_kind, deterministic=True)
    cur = conn.cursor()
    of_kind = "(? IS NULL OR form_kind(dosage_form) = ?)"

    try:
        clean_search = (search or "").strip()
        if clean_search:
            # Enforce max search query length to avoid performance or DOS issues
            if len(clean_search) > 100:
                clean_search = clean_search[:100]

            term = f"%{clean_search}%"
            prefix = f"{clean_search}%"
            exact = clean_search

            count_sql = f"""
                SELECT COUNT(*) FROM medicines
                WHERE (medicine_id LIKE ? COLLATE NOCASE
                   OR brand_name LIKE ? COLLATE NOCASE
                   OR product_name LIKE ? COLLATE NOCASE
                   OR generic_composition LIKE ? COLLATE NOCASE)
                  AND {of_kind}
            """
            cur.execute(count_sql, (term, term, term, term, kind, kind))
            total = cur.fetchone()[0]

            offset = (page - 1) * limit
            data_sql = f"""
                SELECT medicine_id, brand_name, product_name, generic_composition, manufacturer, dosage_form
                FROM medicines
                WHERE (medicine_id LIKE ? COLLATE NOCASE
                   OR brand_name LIKE ? COLLATE NOCASE
                   OR product_name LIKE ? COLLATE NOCASE
                   OR generic_composition LIKE ? COLLATE NOCASE)
                  AND {of_kind}
                ORDER BY
                    CASE
                        WHEN lower(medicine_id) = lower(?) THEN 1
                        WHEN lower(brand_name) = lower(?) THEN 2
                        WHEN lower(product_name) = lower(?) THEN 3
                        WHEN lower(generic_composition) = lower(?) THEN 4
                        WHEN lower(brand_name) LIKE lower(?) THEN 5
                        WHEN lower(product_name) LIKE lower(?) THEN 6
                        WHEN lower(generic_composition) LIKE lower(?) THEN 7
                        ELSE 8
                    END,
                    brand_name COLLATE NOCASE ASC,
                    product_name COLLATE NOCASE ASC
                LIMIT ? OFFSET ?
            """
            cur.execute(
                data_sql,
                (
                    term, term, term, term, kind, kind,
                    exact, exact, exact, exact,
                    prefix, prefix, prefix,
                    limit, offset,
                ),
            )
            rows = cur.fetchall()
        else:
            cur.execute(f"SELECT COUNT(*) FROM medicines WHERE {of_kind}", (kind, kind))
            total = cur.fetchone()[0]

            offset = (page - 1) * limit
            cur.execute(
                f"""
                SELECT medicine_id, brand_name, product_name, generic_composition, manufacturer, dosage_form
                FROM medicines
                WHERE {of_kind}
                ORDER BY brand_name COLLATE NOCASE ASC, product_name COLLATE NOCASE ASC
                LIMIT ? OFFSET ?
                """,
                (kind, kind, limit, offset),
            )
            rows = cur.fetchall()

        total_pages = (total + limit - 1) // limit if total > 0 else 1

        medicines = [
            {
                "medicine_id": row["medicine_id"],
                "brand_name": row["brand_name"] or "",
                "product_name": row["product_name"] or "",
                "generic_composition": row["generic_composition"] or "",
                "manufacturer": row["manufacturer"] or "",
                "dosage_form": row["dosage_form"] or "",
            }
            for row in rows
        ]

        return {
            "medicines": medicines,
            "total": total,
            "page": page,
            "limit": limit,
            "total_pages": total_pages,
        }
    finally:
        conn.close()


@app.get("/api/medicines/{medicine_id}")
def get_medicine_by_id_api(medicine_id: str):
    """
    Return complete information for one medicine by medicine_id.
    Returns 404 if the medicine does not exist.
    """
    clean_id = medicine_id.strip()
    if not clean_id or len(clean_id) > 64:
        raise HTTPException(status_code=404, detail="Medicine not found.")

    conn = get_conn()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT medicine_id, brand_name, product_name, generic_composition, manufacturer, dosage_form,
                   EXISTS (SELECT 1 FROM medicine_checks c WHERE c.medicine_id = medicines.medicine_id) AS checked
            FROM medicines
            WHERE medicine_id = COALESCE(
                (SELECT medicine_id FROM medicine_merges WHERE old_id = ? COLLATE NOCASE), ?) COLLATE NOCASE
            """,
            (clean_id, clean_id),
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Medicine not found.")

        def texts(table: str, column: str) -> list:
            return [r[0] for r in cur.execute(
                f"SELECT {column} FROM {table} WHERE medicine_id = ? ORDER BY id", (row["medicine_id"],))]

        return {
            "medicine_id": row["medicine_id"],
            "brand_name": row["brand_name"] or "",
            "product_name": row["product_name"] or "",
            "generic_composition": row["generic_composition"] or "",
            "manufacturer": row["manufacturer"] or "",
            "dosage_form": row["dosage_form"] or "",
            "ingredients_checked": bool(row["checked"]),
            "uses": texts("medicine_uses", "use_text"),
            "side_effects": texts("medicine_side_effects", "side_effect_text"),
            "precautions": texts("medicine_precautions", "precaution_text"),
        }
    finally:
        conn.close()


def composition_key(composition: str) -> tuple:
    """The same for two products with the same ingredients and strengths, in any order."""
    return tuple(sorted("".join(part.lower().split()) for part in composition.split("+")))


@app.get("/api/medicines/{medicine_id}/same")
def same_medicines_api(medicine_id: str):
    """Other brands with exactly the same ingredients, strengths and dosage form."""
    conn = get_conn()
    conn.row_factory = sqlite3.Row
    try:
        own = conn.execute("SELECT generic_composition, dosage_form FROM medicines WHERE medicine_id = ?", (medicine_id,)).fetchone()
        if not own:
            raise HTTPException(status_code=404, detail="Medicine not found.")
        key = composition_key(own["generic_composition"])
        rows = conn.execute(
            """
            SELECT medicine_id, brand_name, product_name, generic_composition, manufacturer, dosage_form FROM medicines
            WHERE lower(dosage_form) = lower(?) AND medicine_id != ? ORDER BY product_name COLLATE NOCASE
            """,
            (own["dosage_form"], medicine_id),
        )
        return {"medicines": [{column: row[column] or "" for column in row.keys()}
                              for row in rows if composition_key(row["generic_composition"]) == key]}
    finally:
        conn.close()


def adapt_for_frontend(backend_result: dict) -> dict:
    """
    Reshapes identify_medicine()'s output to match what
    src/app/(authenticated)/medidex/scan/page.tsx actually expects.

    Field mapping (backend -> frontend):
      product_name          -> name
      manufacturer           -> manufacturer (unchanged)
      generic_composition    -> composition
      dosage.general_adult_dosage -> typical_dosage_adult
      dosage.frequency        -> frequency
      dosage.maximum_daily_limit -> max_daily_limit
      uses                    -> used_for
      symptoms                -> symptoms (unchanged)
      confidence_level "HIGH"/"MEDIUM"/"LOW" -> match_confidence "high"/"medium"/"low"
      discontinued_status "Active"/other -> discontinued (boolean)

    The frontend's confidence gating checks for
    ["medium", "low", "unverified"].includes(match_confidence) - lowercase
    strings, not the uppercase HIGH/MEDIUM/LOW the backend uses internally.

    status "low_confidence" -> "no_match" (frontend's expected term for
    "we couldn't confidently identify this").
    """
    status = backend_result.get("status")
    error = backend_result.get("error")
    meta = backend_result.get("meta", {})
    product = backend_result.get("identified_product")
    alternatives = backend_result.get("alternatives", [])

    confidence_map = {"HIGH": "high", "MEDIUM": "medium", "LOW": "low"}
    match_confidence = confidence_map.get(meta.get("confidence_level"), "unverified")

    if status == "error":
        return {"status": "error", "detail": error or "Unknown error"}

    if status == "low_confidence" or product is None:
        return {
            "status": "no_match",
            "identified_product": None,
            "alternatives": [
                {
                    "name": alt["product_name"],
                    "manufacturer": None,
                    "match_score": alt["score"],
                }
                for alt in alternatives
            ],
        }

    dosage = product.get("dosage") or {}

    adapted_product = {
        "name": product.get("product_name"),
        "manufacturer": product.get("manufacturer"),
        "composition": product.get("generic_composition"),
        "match_confidence": match_confidence,
        "discontinued": product.get("discontinued_status") != "Active",
        "typical_dosage_adult": dosage.get("general_adult_dosage"),
        "frequency": dosage.get("frequency"),
        "max_daily_limit": dosage.get("maximum_daily_limit"),
        "used_for": product.get("uses", []),
        "symptoms": product.get("symptoms", []),
        "disclaimer": product.get("disclaimer"),
        # Not currently in the DB schema - left null rather than fabricated.
        # Add real columns/fields later if these become available.
        "price_inr": product.get("price"),
        "pack_size_label": product.get("pack_size"),
        "expiry_date": None,
    }

    return {
        "status": "success",
        "identified_product": adapted_product,
        "alternatives": [
            {
                "name": alt["product_name"],
                "manufacturer": None,
                "match_score": alt["score"],
            }
            for alt in alternatives
        ],
    }


async def read_photo(upload: UploadFile) -> bytes:
    contents = await upload.read(MAX_FILE_SIZE_BYTES + 1)
    if len(contents) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="Image is too large. Please upload an image under 10 MB.")
    return contents


@app.post("/api/pill-lookup")
async def pill_lookup(image: UploadFile = File(...)):
    """
    The endpoint the existing frontend (scan/page.tsx) actually calls.
    Wraps /identify's logic through adapt_for_frontend() so the response
    shape matches what that component already expects - no frontend
    rewrite needed.

    Parameter is named `image` (not `file`) because the frontend's
    formData.append("image", file) call sends the multipart field under
    that name - FastAPI requires the parameter name to match the
    multipart field name exactly, or it 422s before reaching this code.
    """
    contents = await read_photo(image)
    suffix = os.path.splitext(image.filename or "")[1] or ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(contents)
        tmp_path = tmp.name

    try:
        backend_result = await run_in_threadpool(identify_medicine, tmp_path)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    return adapt_for_frontend(backend_result)


@app.post("/identify")
async def identify(file: UploadFile = File(...)):
    """
    Accepts an uploaded tablet strip image, runs it through OCR + matching,
    and returns the frozen JSON contract from your original phase plan
    (status, vision_extraction, identified_product, alternatives, meta, error).
    Kept as-is for direct API testing/Phase 12 verification - the frontend
    uses /api/pill-lookup above instead.
    """
    # Save the uploaded file to a temp path so identify_medicine() (which
    # expects a filesystem path, same as PIL.Image.open) can read it.
    contents = await read_photo(file)
    suffix = os.path.splitext(file.filename or "")[1] or ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(contents)
        tmp_path = tmp.name

    try:
        result = await run_in_threadpool(identify_medicine, tmp_path)
    finally:
        # Always clean up the temp file, even if identify_medicine() raises.
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    return result