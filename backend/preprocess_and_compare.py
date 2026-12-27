"""
Phase 5: OpenCV preprocessing pipeline - EVIDENCE-BASED VERSION.

Previous version (deskew + CLAHE + adaptive threshold on grayscale) was
tested against 6 real photos across 3 medicines and consistently made
results WORSE than raw unprocessed OCR. Real findings from that testing:

  - CLAHE hurt every single test case - removed entirely.
  - Adaptive threshold picks up foil dimpling/fabric texture as false text
    edges on real photos - replaced with simple global Otsu threshold.
  - Deskew provided no measurable benefit on any real test photo - removed
    to reduce complexity (can be reintroduced later if a specific photo
    is found to genuinely need it).
  - Grayscale conversion can erase real contrast when text color and
    background color have similar luminance (e.g. red text on gold foil -
    confirmed via histogram analysis showing near-identical grayscale
    values for both). Fix: try individual color channels (B/G/R) instead
    of forcing grayscale, and pick whichever channel actually separates
    text from background for THIS image - this varies per label design.
  - Denoising (fastNlMeansDenoising) genuinely helped on the L-par test
    case (verification score LOW 49.0 -> MEDIUM 75.0) - kept.

Usage:
    python preprocess_and_compare.py path\\to\\photo.jpg

Tries grayscale + each color channel, each through resize+denoise+Otsu,
and reports which one produces the best OCR result by word count. Word
count is a fast proxy only - always confirm with real Phase 9 scoring
(verify_candidates.py / local_pill_lookup.py) before trusting a result.
"""
import sys
import os
import cv2
import numpy as np
import pytesseract

# Uncomment if tesseract.exe isn't on PATH:
# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def load_image(path):
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(f"Could not load image: {path}")
    return img


def resize_if_small(channel, min_dimension=1400):
    """Upscale before processing - OCR accuracy drops sharply below ~20-30px
    character height, which stock/thumbnail-sized photos routinely fall under."""
    h, w = channel.shape[:2]
    scale = min_dimension / min(h, w)
    if scale > 1:
        new_w, new_h = int(w * scale), int(h * scale)
        channel = cv2.resize(channel, (new_w, new_h), interpolation=cv2.INTER_CUBIC)
    return channel


def denoise(gray):
    """Remove speckle/camera noise while preserving text edges.
    Confirmed helpful in real testing (L-par photo: 49.0 -> 75.0 score)."""
    return cv2.fastNlMeansDenoising(gray, h=10, templateWindowSize=7, searchWindowSize=21)


def otsu_threshold(gray):
    """Simple global threshold - confirmed more reliable than adaptive
    threshold on real foil-strip photos with fine texture noise."""
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    return binary


def process_channel(channel):
    """The original confirmed-working pipeline: resize -> denoise -> Otsu threshold."""
    resized = resize_if_small(channel)
    denoised = denoise(resized)
    binary = otsu_threshold(denoised)
    return binary


def gamma_correct(gray, gamma=2.2):
    """
    Brightens dark images non-linearly (gamma > 1 boosts shadows more than
    highlights, unlike simple addition which would blow out already-bright
    areas). Targets underexposed photos where OCR finds literally nothing -
    confirmed real failure mode (paracip650_b.jpg: 0 words on every prior variant).
    """
    inv_gamma = 1.0 / gamma
    table = np.array([((i / 255.0) ** inv_gamma) * 255 for i in range(256)]).astype("uint8")
    return cv2.LUT(gray, table)


def process_channel_gamma(channel):
    """Pipeline variant: resize -> gamma correct -> denoise -> Otsu.
    New case for the ensemble, targets dark/underexposed photos specifically."""
    resized = resize_if_small(channel)
    brightened = gamma_correct(resized)
    denoised = denoise(brightened)
    binary = otsu_threshold(denoised)
    return binary


def process_channel_denoise_only(channel):
    """Pipeline variant: resize -> denoise -> NO threshold (keep grayscale).
    New case for the ensemble - some Tesseract configs read grayscale better
    than hard-binarized images, worth trying as a distinct case rather than
    assuming threshold always helps."""
    resized = resize_if_small(channel)
    denoised = denoise(resized)
    return denoised


def run_ocr_on_array(img_array):
    return pytesseract.image_to_string(img_array)


def run_ocr_raw(image_path):
    from PIL import Image
    img = Image.open(image_path)
    return pytesseract.image_to_string(img)


def count_real_words(text):
    return len([w for w in text.split() if any(c.isalnum() for c in w)])


def find_best_channel(image_path, save_debug_images=True):
    """
    Tries grayscale + B/G/R channels, each through THREE processing cases:
      - standard: resize -> denoise -> Otsu threshold
      - gamma: resize -> gamma correct -> denoise -> Otsu threshold (for dark photos)
      - denoise_only: resize -> denoise, no threshold (some cases read better ungrayscale-binarized)

    12 total variants (4 channels x 3 cases). Returns list of
    (variant_name, word_count, text) sorted best-first by word count.
    Caller should still run real Phase 9 scoring for the final call -
    word count is a fast proxy only.
    """
    img = load_image(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    b, g, r = cv2.split(img)

    base, ext = os.path.splitext(image_path)
    channels = [
        ("grayscale", gray),
        ("blue_channel", b),
        ("green_channel", g),
        ("red_channel", r),
    ]
    cases = [
        ("standard", process_channel),
        ("gamma", process_channel_gamma),
        ("denoise_only", process_channel_denoise_only),
    ]

    results = []
    for channel_name, channel in channels:
        for case_name, process_fn in cases:
            variant_name = f"{channel_name}_{case_name}"
            processed = process_fn(channel)
            text = run_ocr_on_array(processed)
            word_count = count_real_words(text)
            results.append((variant_name, word_count, text))
            if save_debug_images:
                cv2.imwrite(f"{base}_{variant_name}.png", processed)

    results.sort(key=lambda r: -r[1])
    return results


def compare(image_path):
    print(f"Image: {image_path}")
    print("=" * 70)

    print("\n--- BASELINE (raw, no preprocessing) ---")
    raw_text = run_ocr_raw(image_path)
    raw_words = count_real_words(raw_text)
    print(f"words: {raw_words}")
    print(repr(raw_text[:300]))

    print("\n--- CHANNEL COMPARISON (resize + denoise + Otsu, per channel) ---")
    results = find_best_channel(image_path)
    for name, word_count, text in results:
        print(f"\n{name}: {word_count} words")
        print(repr(text[:300]))

    print("\n" + "=" * 70)
    print("SUMMARY (by word count - verify with Phase 9 scoring for the real answer):")
    print(f"  {raw_words:>3} words  -  baseline (no preprocessing)")
    for name, wc, _ in results:
        print(f"  {wc:>3} words  -  {name}")


def get_all_variants(image_path):
    """
    Returns (variant_name, ocr_text) for baseline + grayscale + each color
    channel, all through the confirmed resize+denoise+Otsu pipeline where
    applicable. Baseline is raw/unprocessed.
    """
    variants = [("baseline", run_ocr_raw(image_path))]
    channel_results = find_best_channel(image_path, save_debug_images=False)
    for name, _, text in channel_results:
        variants.append((name, text))
    return variants


def identify_best_variant(image_path, verify_fn, conn):
    """
    Runs every preprocessing variant, scores each through the REAL Phase 9
    verify_candidates() function (not word count), and returns the variant
    and result with the highest combined_score.

    verify_fn: pass local_pill_lookup.verify_candidates (or equivalent)
    conn: an open sqlite3 connection to ayuva.db

    This exists because real multi-photo testing showed no single
    preprocessing method wins consistently - the only reliable strategy
    is to try all of them and let the actual identification scoring
    (which already exists and is tested) pick the winner per-image.
    """
    variants = get_all_variants(image_path)

    best_variant_name = None
    best_result = None
    best_score = -1
    all_results = []

    for variant_name, text in variants:
        results = verify_fn(conn, text)
        top = results[0] if results else None
        score = top["combined_score"] if top else 0
        all_results.append((variant_name, text, results))
        if score > best_score:
            best_score = score
            best_variant_name = variant_name
            best_result = results

    return {
        "winning_variant": best_variant_name,
        "winning_results": best_result,
        "all_variant_results": all_results,
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python preprocess_and_compare.py path\\to\\image.jpg")
        sys.exit(1)
    compare(sys.argv[1])