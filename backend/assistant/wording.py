"""Repairs casual spelling ("i hav feaver", "hlo") so that the word patterns and the search still work."""
import difflib
import json
import os
import re
from functools import lru_cache

# Too short or too far from the right word for the matching below
_SHORT = {
    "hlo": "hello", "hlw": "hello", "helo": "hello", "hii": "hi", "hai": "hi", "heyy": "hey", "thnx": "thanks", "thx": "thanks",
    "tq": "thanks", "ty": "thanks", "wat": "what", "wht": "what", "wt": "what", "plz": "please", "pls": "please",
    "u": "you", "ur": "your", "r": "are", "hv": "have", "hav": "have", "havin": "having", "cn": "can", "shud": "should",
    "abt": "about", "tab": "tablet", "tabs": "tablets", "med": "medicine", "meds": "medicines", "temp": "temperature",
    "coff": "cough", "couph": "cough", "caugh": "cough", "cof": "cough", "diarrhea": "diarrhoea", "diarrea": "diarrhoea", "loosemotion": "loose motion", "loosemotions": "loose motions",
    "bukhar": "fever", "jwaram": "fever", "pcm": "paracetamol", "doc": "doctor", "hosptl": "hospital", "tomy": "tummy",
    "stomache": "stomach", "hart": "heart",
}
_WORDS = """
fever temperature headache cough cold throat stomach tummy vomiting vomit diarrhoea constipation acidity indigestion heartburn
toothache tooth teeth period periods nosebleed bleeding tablet tablets medicine medicines doctor hospital paracetamol ibuprofen
combiflam aspirin antibiotic antibiotics dengue malaria chloroquine hepatitis jaundice pressure hypertension snake scratched
bitten rabies vaccine injection burnt burning toothpaste breathing breathe choking seizure unconscious pregnant breastfeed
symptoms treatment prevent headaches sneezing thanks thank hello morning swallowed bleach kerosene overdose allergic allergy leaking
""".split()


@lru_cache(maxsize=1)
def _known() -> frozenset:
    """Words that are already right: every word in the guidelines."""
    path = os.path.join(os.path.dirname(__file__), "data", "guideline_passages.json")
    with open(path, encoding="utf-8") as f:
        return frozenset(re.findall(r"[a-z]+", " ".join(p["text"] for p in json.load(f)).lower())) | set(_WORDS)


def _repair(match: "re.Match") -> str:
    word = match.group(0)
    lower = word.lower()
    if lower in _SHORT:
        return _SHORT[lower]
    if len(lower) < 4 or lower in _known():
        return word
    close = difflib.get_close_matches(lower, [w for w in _WORDS if w[0] == lower[0]], n=1, cutoff=0.83)
    return close[0] if close else word


def tidy(question: str) -> str:
    return re.sub(r"\bheart burn\b", "heartburn", re.sub(r"[A-Za-z]+", _repair, question), flags=re.I)
