"""
Search over the health guidelines that the assistant is allowed to answer from.

The passages come from the PDFs in Ayuva_Rag/knowledge_base (health ministry of India,
WHO and ICRC). Each one is stored with its PDF page numbers and a 384-number vector made
with BAAI/bge-small-en-v1.5. There are about 700 passages, so a plain numpy dot product
is fast enough and no vector database is needed.
"""
import json
import os
import re
import threading
from functools import lru_cache
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"

# Below this score even the best passage is about something else. Measured on 44 test
# questions: covered topics scored 0.63 or more, unrelated ones mostly under 0.63.
# The scores overlap a little, so a language model makes the final "is it answered?" check.
MIN_SCORE = 0.625
# Lower when the question already names a covered illness or injury ("my cat scratched me")
MIN_SCORE_NAMED = 0.5
# All passages for one question together, so that they fit in answer.CONTEXT
MAX_CHARS = 7000

TOPICS = [
    "fever", "colds", "coughs", "headaches", "stomach problems", "first aid", "dog and snake bites", "burns", "dengue", "malaria",
    "high blood pressure", "hepatitis",
]

_lock = threading.Lock()
_loaded: Dict[str, Any] = {}


@lru_cache(maxsize=None)
def _read(name: str) -> List[Dict[str, Any]]:
    with open(os.path.join(DATA_DIR, name), encoding="utf-8") as f:
        return json.load(f)


def _load() -> Dict[str, Any]:
    with _lock:
        if not _loaded:
            from fastembed import TextEmbedding  # slow to import, so only when first needed

            passages = _read("guideline_passages.json")
            vectors = np.load(os.path.join(DATA_DIR, "guideline_vectors.npy"))
            if len(passages) != len(vectors):
                raise RuntimeError("Guideline passages and vectors do not match. Rebuild both.")
            # The first run downloads the model (about 70 MB) into this folder
            model = TextEmbedding(EMBEDDING_MODEL, cache_dir=os.path.join(DATA_DIR, "model"))
            parts = _read("guideline_parts.json")
            part_vectors = np.load(os.path.join(DATA_DIR, "guideline_part_vectors.npy")).astype("float32")
            if len(parts) != len(part_vectors):
                raise RuntimeError("Guideline parts and vectors do not match. Run: python -m assistant.build_parts")
            _loaded.update(passages=passages, vectors=vectors, model=model, parts=parts, part_vectors=part_vectors)
    return _loaded


def embed(texts: List[str]) -> np.ndarray:
    vectors = np.asarray(list(_load()["model"].embed(texts)), dtype="float32")
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


# When a question names one of these, only its own guidelines and the general emergency one are
# searched. Without this, "dog bite" also finds snakebite pages, and their first aid is different.
_GENERAL = "Basic Emergency Care"
_NAMED = {
    r"dog|cat|monkey|rabies|rabid|animal bite": ["Rabies"],
    r"snake|venom": ["Snakebite"],
    r"dengue": ["Dengue"],
    r"chikungunya|zika|yellow fever": ["Dengue, chikungunya"],
    r"malaria": ["Malaria"],
    r"hepatitis|jaundice|liver": ["Viral hepatitis"],
    r"burn|burns|burnt|scald\w*": ["Burn injuries"],
    r"blood pressure|bp|hypertension": ["High blood pressure"],
}
_FIRST_AID = re.compile(
    r"what (should|do|can|must) (i|we|you) (not )?do|first aid|treat|how (do|to|can)\b.*\b(stop|help)"
    r"|\b(bite|bites|bit|bitten|scratch\w*|burn|burns|burnt|scald\w*)\b", re.I)


def _allowed(question: str) -> Optional[List[int]]:
    """Which passages to search, or None for all of them."""
    passages = _load()["passages"]
    titles = [t for words, names in _NAMED.items() if re.search(rf"\b({words})\b", question, re.I) for t in names]
    if not titles:
        return None
    return [i for i, p in enumerate(passages) if p["title"].startswith((*titles, _GENERAL))]


def _part(part: Dict[str, Any]) -> Dict[str, Any]:
    return {**_read("guideline_passages.json")[part["passage"]], "text": part["text"]}


def first_aid_passages(sources: List[Tuple[str, str]]) -> List[Dict[str, Any]]:
    """The part behind each (start of the title, phrase) pair in first_aid.py, in the same order."""
    parts = [_part(part) for part in _read("guideline_parts.json")]
    return [
        next(p for p in parts if p["title"].startswith(title) and phrase in re.sub(r"\s+", " ", p["text"]))
        for title, phrase in sources
    ]


def search(question: str, limit: int = 7, first: Sequence[Dict[str, Any]] = ()) -> List[Dict[str, Any]]:
    """
    The parts of the guidelines closest to a question, or [] when no guideline covers it.
    Parts given in "first" are always included, at the start.

    First the best passages are found, then the best parts inside them. A passage is up to two
    pages long, and a small model answers faster and better from only the lines that matter.
    """
    data = _load()
    asked = [question]
    if _FIRST_AID.search(question):
        asked.append(f"{question} First aid steps: do and do not")
    questions = embed(asked)
    allowed = _allowed(question)
    indexes = np.arange(len(data["passages"])) if allowed is None else np.array(allowed)
    scores = data["vectors"][indexes] @ questions.T
    if scores[:, 0].max() < (MIN_SCORE if allowed is None else MIN_SCORE_NAMED):
        return list(first)
    best = scores.max(axis=1)
    # A passage far below the best one only adds noise
    passages = {int(indexes[i]) for i in np.argsort(-best)[:12] if best[i] >= best.max() - 0.12}

    candidates = [i for i, part in enumerate(data["parts"]) if part["passage"] in passages]
    part_scores = (data["part_vectors"][candidates] @ questions.T).mean(axis=1)
    found = list(first)
    for i in np.argsort(-part_scores):
        if len(found) == limit:
            break
        part = data["parts"][candidates[i]]
        if part["text"] in [f["text"] for f in found]:  # one page can be in two passages
            continue
        if sum(len(f["text"]) for f in found) + len(part["text"]) <= MAX_CHARS:
            found.append(_part(part))
    return found
