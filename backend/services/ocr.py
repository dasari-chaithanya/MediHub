"""Reads the text on a medicine photo with Tesseract, several ways."""
import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from typing import List

import cv2
import numpy as np
import pytesseract
from PIL import Image, ImageOps, UnidentifiedImageError

from preprocess_and_compare import (
    process_channel,
    process_channel_denoise_only,
    process_channel_gamma,
)

WINDOWS_TESSERACT = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
MAX_SIDE = 2400
OCR_TIMEOUT_SECONDS = 25

if not shutil.which("tesseract") and os.path.exists(WINDOWS_TESSERACT):
    pytesseract.pytesseract.tesseract_cmd = WINDOWS_TESSERACT
# One thread per Tesseract process: we already run several at once.
os.environ.setdefault("OMP_THREAD_LIMIT", "1")


class UnreadableImage(Exception):
    """The file is not an image that can be opened."""


def tesseract_available() -> bool:
    try:
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def load_upright(image_path: str) -> np.ndarray:
    try:
        with Image.open(image_path) as img:
            img = ImageOps.exif_transpose(img).convert("RGB")
            img.thumbnail((MAX_SIDE, MAX_SIDE))
            return cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2BGR)
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise UnreadableImage(str(exc)) from exc


def _read(image: np.ndarray) -> str:
    try:
        return pytesseract.image_to_string(image, timeout=OCR_TIMEOUT_SECONDS)
    except RuntimeError:  # this attempt timed out; the others still count
        return ""


def read_label(image_path: str) -> List[str]:
    """Text from every reading: raw photo, 4 colour channels x 3 clean-ups, and turned photos."""
    img = load_upright(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    channels = [gray, *cv2.split(img)]
    jobs = [lambda: _read(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))]
    for channel in channels:
        for process in (process_channel, process_channel_gamma, process_channel_denoise_only):
            jobs.append(lambda c=channel, p=process: _read(p(c)))
    for turn in (cv2.ROTATE_180, cv2.ROTATE_90_CLOCKWISE, cv2.ROTATE_90_COUNTERCLOCKWISE):
        jobs.append(lambda t=turn: _read(cv2.rotate(gray, t)))
        jobs.append(lambda t=turn: _read(process_channel_denoise_only(cv2.rotate(gray, t))))
    with ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        return [text for text in pool.map(lambda job: job(), jobs) if text.strip()]
