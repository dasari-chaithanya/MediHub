"""
Raw OCR test - Phase 6 verification only.
No preprocessing, no DB, no fuzzy matching. Just: image in, raw text out.
This tells us the TRUE baseline of what Tesseract sees before we improve anything.

Usage:
    python ocr_raw_test.py path\\to\\tablet_photo.jpg

Requires: pip install pytesseract pillow
If tesseract.exe isn't on PATH, uncomment and set the line below.
"""
import sys
import pytesseract
from PIL import Image

# Uncomment and edit this line if you get "tesseract is not installed or not in your PATH":
# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def run_raw_ocr(image_path):
    print(f"Loading image: {image_path}")
    img = Image.open(image_path)
    print(f"Image size: {img.size}, mode: {img.mode}")
    print()

    print("--- RAW TESSERACT OUTPUT (no preprocessing) ---")
    text = pytesseract.image_to_string(img)
    print(repr(text))
    print()
    print("--- SAME OUTPUT, LINE BY LINE ---")
    for i, line in enumerate(text.splitlines()):
        if line.strip():
            print(f"  line {i}: {line!r}")

    print()
    print("--- CONFIDENCE DATA (per detected word) ---")
    data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
    for i in range(len(data["text"])):
        word = data["text"][i].strip()
        conf = data["conf"][i]
        if word:
            print(f"  word={word!r}  confidence={conf}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python ocr_raw_test.py path\\to\\image.jpg")
        sys.exit(1)
    run_raw_ocr(sys.argv[1])