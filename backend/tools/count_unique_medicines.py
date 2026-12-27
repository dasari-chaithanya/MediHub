import json
from pathlib import Path

SEED_DIR = Path(__file__).resolve().parents[2] / "data-source" / "seed_data"

files = sorted(SEED_DIR.glob("ayuva_medicines_seed_batch*.json"))

all_medicines = []

for file in files:
    with open(file, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Handles either a direct list or {"medicines": [...]}
    if isinstance(data, list):
        medicines = data
    elif isinstance(data, dict) and "medicines" in data:
        medicines = data["medicines"]
    else:
        raise ValueError(f"Unknown structure in {file}")

    print(f"{file.name}: {len(medicines)} records")
    all_medicines.extend(medicines)

print("\n--------------------------------")
print(f"Total records: {len(all_medicines)}")

unique_ids = {
    m.get("medicine_id")
    for m in all_medicines
    if m.get("medicine_id")
}

print(f"Unique medicine IDs: {len(unique_ids)}")

# Product-level uniqueness
unique_products = {}

for m in all_medicines:
    key = (
        str(m.get("brand_name", "")).strip().lower(),
        str(m.get("generic_composition", "")).strip().lower(),
        str(m.get("strength", "")).strip().lower(),
        str(m.get("dosage_form", "")).strip().lower(),
        str(m.get("manufacturer", "")).strip().lower(),
    )

    unique_products[key] = m

print(f"Unique products: {len(unique_products)}")

print("\nDuplicates:")
print("--------------------------------")

seen = set()

for m in all_medicines:
    key = (
        str(m.get("brand_name", "")).strip().lower(),
        str(m.get("generic_composition", "")).strip().lower(),
        str(m.get("strength", "")).strip().lower(),
        str(m.get("dosage_form", "")).strip().lower(),
        str(m.get("manufacturer", "")).strip().lower(),
    )

    if key in seen:
        print(
            m.get("medicine_id"),
            "|",
            m.get("brand_name"),
            "|",
            m.get("strength")
        )
    else:
        seen.add(key)