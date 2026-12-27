-- AYUVA medicine database schema
-- SQLite now; identical structure ports to PostgreSQL later (see db_manager.py notes)
CREATE TABLE IF NOT EXISTS medicines (
    medicine_id TEXT PRIMARY KEY,
    brand_name TEXT NOT NULL,
    product_name TEXT NOT NULL,
    generic_composition TEXT NOT NULL,
    manufacturer TEXT,
    strength TEXT,
    dosage_form TEXT,
    price TEXT,
    pack_size TEXT,
    discontinued_status TEXT,
    disclaimer TEXT,
    verification_note TEXT
);
CREATE TABLE IF NOT EXISTS medicine_uses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_id TEXT NOT NULL REFERENCES medicines(medicine_id),
    use_text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS medicine_symptoms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_id TEXT NOT NULL REFERENCES medicines(medicine_id),
    symptom_text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS medicine_dosage (
    medicine_id TEXT PRIMARY KEY REFERENCES medicines(medicine_id),
    general_adult_dosage TEXT,
    frequency TEXT,
    maximum_daily_limit TEXT,
    notes TEXT
);
CREATE TABLE IF NOT EXISTS medicine_side_effects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_id TEXT NOT NULL REFERENCES medicines(medicine_id),
    side_effect_text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS medicine_precautions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_id TEXT NOT NULL REFERENCES medicines(medicine_id),
    precaution_text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS medicine_aliases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_id TEXT NOT NULL REFERENCES medicines(medicine_id),
    alias_text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS medicine_ocr_variations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_id TEXT NOT NULL REFERENCES medicines(medicine_id),
    ocr_variation_text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS medicine_brand_variations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_id TEXT NOT NULL REFERENCES medicines(medicine_id),
    brand_variation_text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS medicine_strength_variations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_id TEXT NOT NULL REFERENCES medicines(medicine_id),
    strength_variation_text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS medicine_alternatives (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_id TEXT NOT NULL REFERENCES medicines(medicine_id),
    alternative_text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS medicine_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    medicine_id TEXT NOT NULL REFERENCES medicines(medicine_id),
    source_url TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_uses_medicine ON medicine_uses(medicine_id);
CREATE INDEX IF NOT EXISTS idx_symptoms_medicine ON medicine_symptoms(medicine_id);
CREATE INDEX IF NOT EXISTS idx_side_effects_medicine ON medicine_side_effects(medicine_id);
CREATE INDEX IF NOT EXISTS idx_precautions_medicine ON medicine_precautions(medicine_id);
CREATE INDEX IF NOT EXISTS idx_aliases_medicine ON medicine_aliases(medicine_id);
CREATE INDEX IF NOT EXISTS idx_ocr_medicine ON medicine_ocr_variations(medicine_id);
CREATE INDEX IF NOT EXISTS idx_brand_var_medicine ON medicine_brand_variations(medicine_id);
CREATE INDEX IF NOT EXISTS idx_strength_var_medicine ON medicine_strength_variations(medicine_id);
CREATE INDEX IF NOT EXISTS idx_alternatives_medicine ON medicine_alternatives(medicine_id);
CREATE INDEX IF NOT EXISTS idx_sources_medicine ON medicine_sources(medicine_id);

-- Health Locker documents schema
CREATE TABLE IF NOT EXISTS health_documents (
    document_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT NOT NULL,
    document_type TEXT NOT NULL,
    file_name TEXT NOT NULL,
    file_path TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    file_size INTEGER NOT NULL,
    uploaded_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_health_docs_user_id ON health_documents(user_id);
CREATE INDEX IF NOT EXISTS idx_health_docs_uploaded_at ON health_documents(uploaded_at);
CREATE INDEX IF NOT EXISTS idx_health_docs_type ON health_documents(document_type);

-- Medicines whose ingredients were checked against a second source (see fix_medicine_sources.py)
CREATE TABLE IF NOT EXISTS medicine_checks (
    medicine_id TEXT PRIMARY KEY REFERENCES medicines(medicine_id),
    checked_against TEXT NOT NULL
);

-- Second ids of medicines that were listed twice (see fix_duplicate_medicines.py)
CREATE TABLE IF NOT EXISTS medicine_merges (
    old_id TEXT PRIMARY KEY,
    medicine_id TEXT NOT NULL REFERENCES medicines(medicine_id)
);
