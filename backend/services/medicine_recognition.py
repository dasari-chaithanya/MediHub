"""
Medicine Recognition Engine Abstraction for AYUVA.

This module provides an extensible interface (MedicineRecognitionEngine) to decouple
the FastAPI API layer and database resolution from the underlying visual recognition model.

When a visual recognition model (e.g. PyTorch, ONNX, YOLO, CLIP, embeddings) is trained
and available in Stage B, implement a new MedicineRecognitionEngine subclass and register it
via set_recognition_engine().
"""

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional


# Configurable defaults
CONFIDENCE_THRESHOLD = float(os.getenv("RECOGNITION_CONFIDENCE_THRESHOLD", "0.70"))
MAX_CANDIDATES = int(os.getenv("RECOGNITION_MAX_CANDIDATES", "5"))
MAX_FILE_SIZE_BYTES = int(os.getenv("MAX_IMAGE_SIZE_BYTES", str(10 * 1024 * 1024)))  # 10 MB

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}


@dataclass
class EngineCandidate:
    medicine_id: str
    confidence: float
    # What was actually read on the label, so the person can judge the match.
    evidence: Optional[dict] = None


@dataclass
class RecognitionEngineResult:
    """
    Status can be:
      - 'success' (engine produced candidates)
      - 'low_confidence' (engine ran, but the label was not read well enough to be sure)
      - 'no_match' (text was read, but no medicine in the database fits)
      - 'model_unavailable' (no recognition model currently loaded/active)
      - 'invalid_image' (image could not be decoded or was corrupt)
      - 'processing_error' (internal error during image processing)
    """
    status: str
    candidates: List[EngineCandidate] = field(default_factory=list)


class MedicineRecognitionEngine(ABC):
    """Abstract interface for pluggable medicine recognition models."""

    @abstractmethod
    def recognize(
        self, image_bytes: bytes, image_path: Optional[str] = None
    ) -> RecognitionEngineResult:
        """
        Process the image and return candidate medicine IDs with confidence scores.
        """
        pass


class PlaceholderRecognitionEngine(MedicineRecognitionEngine):
    """
    Used in tests.
    Explicitly reports 'model_unavailable' so no fake or hallucinated predictions are made.
    """

    def recognize(
        self, image_bytes: bytes, image_path: Optional[str] = None
    ) -> RecognitionEngineResult:
        return RecognitionEngineResult(
            status="model_unavailable",
            candidates=[],
        )


class LabelRecognitionEngine(MedicineRecognitionEngine):
    """Reads the printed label with OCR and matches it strictly (see label_matcher.py)."""

    STATUS = {"match": "success", "possible": "low_confidence", "no_match": "no_match"}

    def recognize(
        self, image_bytes: bytes, image_path: Optional[str] = None
    ) -> RecognitionEngineResult:
        from local_pill_lookup import match_photo
        from services.ocr import UnreadableImage, tesseract_available

        if not tesseract_available():
            return RecognitionEngineResult(status="model_unavailable")
        try:
            result = match_photo(image_path)
        except UnreadableImage:
            return RecognitionEngineResult(status="invalid_image")
        return RecognitionEngineResult(
            status=self.STATUS[result.status],
            candidates=[
                EngineCandidate(
                    medicine_id=c.medicine_id,
                    confidence=c.score / 100,
                    evidence={
                        "name_read": c.name_read,
                        "strength_read": c.strengths_read,
                        "ingredients_read": len(c.ingredients_read),
                        "ingredients_total": len(c.ingredients_read) + len(c.ingredients_missing),
                        "other_ingredients_read": bool(c.other_ingredients_read),
                    },
                )
                for c in result.candidates
            ],
        )


# Global engine singleton
_CURRENT_ENGINE: MedicineRecognitionEngine = LabelRecognitionEngine()


def get_recognition_engine() -> MedicineRecognitionEngine:
    """Returns the currently registered recognition engine."""
    return _CURRENT_ENGINE


def set_recognition_engine(engine: MedicineRecognitionEngine) -> None:
    """Sets/replaces the active recognition engine (useful for tests and model swapping)."""
    global _CURRENT_ENGINE
    _CURRENT_ENGINE = engine
