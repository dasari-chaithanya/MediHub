"""
Cuts the guideline passages into short parts and makes a vector for each one. A passage is up to
two pages long; a small model answers faster and better from only the lines that matter.

Run it after changing data/guideline_passages.json:
    python -m assistant.build_parts
"""
import json
import os
import re
from typing import List

import numpy as np
from fastembed import TextEmbedding

from assistant.guidelines import DATA_DIR, EMBEDDING_MODEL


def cut(text: str, size: int = 800) -> List[str]:
    """Parts of about `size` characters, cut between sentences. Neighbours share one sentence."""
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]
    parts: List[str] = []
    current: List[str] = []
    for sentence in sentences:
        if current and len(" ".join(current)) + len(sentence) > size:
            parts.append(" ".join(current))
            current = current[-1:] if len(current[-1]) < size // 2 else []
        current.append(sentence)
    return parts + [" ".join(current)] if current else parts


def main() -> None:
    with open(os.path.join(DATA_DIR, "guideline_passages.json"), encoding="utf-8") as f:
        passages = json.load(f)
    parts = [{"passage": i, "text": text} for i, p in enumerate(passages) for text in cut(p["text"])]
    model = TextEmbedding(EMBEDDING_MODEL, cache_dir=os.path.join(DATA_DIR, "model"))
    vectors = np.array(list(model.embed([p["text"] for p in parts])), dtype="float32")
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    np.save(os.path.join(DATA_DIR, "guideline_part_vectors.npy"), vectors.astype("float16"))
    with open(os.path.join(DATA_DIR, "guideline_parts.json"), "w", encoding="utf-8") as f:
        json.dump(parts, f, ensure_ascii=False)
    print(f"{len(parts)} parts from {len(passages)} passages")


if __name__ == "__main__":
    main()
