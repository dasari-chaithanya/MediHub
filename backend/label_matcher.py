"""
Decides which medicine a label belongs to, and refuses when it is not sure.

A medicine is only reported as a "match" when ALL of these were read:
  1. its full product name, including suffixes such as "D", "AT" or "650"
  2. every one of its ingredients, and no ingredient it does not contain
  3. the strength of every ingredient
and no other medicine in the database fits as well.

Anything less is "possible" (the person has to pick from the pack) or
"no_match". A wrong answer can hurt someone; "please check" cannot.
"""
import json
import os
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from rapidfuzz import fuzz, process

NAME_MATCH = 90       # similarity needed to say the product name was read
NAME_POSSIBLE = 75    # similarity needed to list a product as a possibility
INGREDIENT_MATCH = 86
MAX_POSSIBLE = 5
MIN_POSSIBLE_SCORE = 60  # below this the name was a chance resemblance, so nothing is listed

VOCABULARY_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ingredient_names.json")

FORM_WORDS = {
    "tablet", "tablets", "capsule", "capsules", "syrup", "suspension", "injection", "cream",
    "gel", "ointment", "drops", "sachet", "lotion", "solution", "ip", "bp", "usp", "mg", "mcg",
    "soft", "gelatin", "chewable", "strip", "of", "the", "and", "with",
}
SALT_WORDS = {
    "hydrochloride", "hcl", "sodium", "potassium", "calcium", "magnesium", "maleate", "besylate",
    "besilate", "sulfate", "sulphate", "phosphate", "tartrate", "succinate", "fumarate", "mesylate",
    "citrate", "acetate", "oxalate", "bisulfate", "bisulphate", "trihydrate", "dihydrate",
    "monohydrate", "hydrate", "hemihydrate", "dihydrochloride", "medoxomil", "axetil", "proxetil",
    "propionate", "dipropionate", "valerate", "nitrate", "bromide", "hydrobromide", "tromethamine",
    "trometamol", "gluconate", "stearate", "anhydrous", "etexilate", "bitartrate", "hyclate",
    "sr", "er", "pr", "xr", "extended", "sustained", "prolonged", "controlled", "release", "ip", "bp",
}
SYNONYMS = {
    "amoxycillin": "amoxicillin", "amoxycilin": "amoxicillin", "aluminum": "aluminium",
    "mecobalamin": "methylcobalamin", "thyroxine": "levothyroxine", "acetaminophen": "paracetamol",
    "torasemide": "torsemide", "clavulanate": "clavulanicacid", "clavulanic": "clavulanicacid",
    "ethamsylate": "etamsylate", "cholecalciferol": "vitamind", "vitamindd": "vitamind",
    "acetylsalicylicacid": "aspirin", "vitaminc": "ascorbicacid", "vitamine": "tocopheryl", "furosamide": "furosemide", "frusemide": "furosemide",
}
UNIT = r"(mg|mcg|µg|ug|gm|g|%|iu)"
TO_MG = {"mg": 1.0, "mcg": 0.001, "µg": 0.001, "ug": 0.001, "g": 1000.0, "gm": 1000.0}


def ingredient_key(name: str) -> str:
    name = re.sub(r"\(.*?\)", " ", name.lower())
    words = re.findall(r"[a-z]+", re.split(r"\d", name)[0])
    core = [w for w in words if w not in SALT_WORDS] or words
    key = "".join(core[:3])
    return SYNONYMS.get(key, key)


def strengths_in(text: str) -> List[Tuple[float, str]]:
    """Every amount written in the text, as (amount, 'mg' | '%' | 'iu')."""
    found = []
    text = text.lower().replace(",", "")
    for m in re.finditer(r"(?<![\d.])(\d+(?:\.\d+)?)\s*" + UNIT + r"(?![a-z])", text):
        number, unit = m.groups()
        # "2. 5 mg" is a broken "2.5 mg", not "5 mg".
        if len(number) == 1 and re.search(r"\d[\s.\-]{1,2}$", text[:m.start()]):
            continue
        if unit in TO_MG:
            found.append((round(float(number) * TO_MG[unit], 6), "mg"))
        else:
            found.append((float(number), unit))
    return found


def name_tokens(text: str) -> List[str]:
    return re.findall(r"[a-z]+|\d+(?:\.\d+)?", text.lower())


def product_key(product_name: str) -> str:
    return "".join(t for t in name_tokens(product_name) if t not in FORM_WORDS)


@dataclass
class Medicine:
    medicine_id: str
    product_name: str
    name_key: str
    brand_key: str
    ingredients: Dict[str, Optional[Tuple[float, str]]]

    @property
    def signature(self):
        return tuple(sorted((k, v or (0, "")) for k, v in self.ingredients.items()))


@dataclass
class Candidate:
    medicine_id: str
    product_name: str
    score: float
    name_read: bool
    ingredients_read: List[str] = field(default_factory=list)
    ingredients_missing: List[str] = field(default_factory=list)
    other_ingredients_read: List[str] = field(default_factory=list)
    strengths_read: bool = False


@dataclass
class MatchResult:
    status: str  # "match" | "possible" | "no_match"
    candidates: List[Candidate]
    reason: str


def parse_composition(composition: str) -> Dict[str, Optional[Tuple[float, str]]]:
    parsed = {}
    for part in re.split(r"\s\+\s", composition or ""):
        key = ingredient_key(part)
        if key:
            amounts = strengths_in(re.sub(r"\(.*?\)", " ", part))
            parsed[key] = amounts[0] if amounts else None
    return parsed


class LabelMatcher:
    def __init__(self, rows, extra_ingredients=()):
        """rows: (medicine_id, brand_name, product_name, generic_composition)"""
        self.medicines = [
            Medicine(mid, product, product_key(product), product_key(brand), parse_composition(comp))
            for mid, brand, product, comp in rows
        ]
        vocabulary = {k for m in self.medicines for k in m.ingredients}
        vocabulary |= {ingredient_key(n) for n in extra_ingredients}
        # Two- and three-letter names match by accident too easily.
        self.vocabulary = sorted(
            k for k in vocabulary if len(k) >= 4 and k not in ("elemental", "chloride") and "eqto" not in k
        )
        self.vocabulary_set = set(self.vocabulary)
        self.brands = {m.brand_key for m in self.medicines}

    # ---- reading the label ----

    def _windows(self, tokens: List[str], size: int) -> Set[str]:
        return {
            "".join(tokens[i:i + n])
            for n in range(1, size + 1)
            for i in range(len(tokens) - n + 1)
        }

    def read_ingredients(self, text: str) -> Set[str]:
        words = [w for w in re.findall(r"[a-z]+", text.lower()) if w not in SALT_WORDS]
        found = set()
        used = set()
        # Longest phrases first, so "folic acid" is not also read as something shorter.
        for size in (3, 2, 1):
            for i in range(len(words) - size + 1):
                span = range(i, i + size)
                if used.intersection(span):
                    continue
                phrase = "".join(words[i:i + size])
                phrase = SYNONYMS.get(phrase, phrase)
                if len(phrase) < 4:
                    continue
                if phrase in self.vocabulary_set:
                    hit = phrase
                elif size == 1 and len(phrase) >= 7 and phrase not in self.brands:
                    # Each word counts for its single closest ingredient only, so
                    # "esomeprazole" is never also read as "omeprazole".
                    best = process.extractOne(
                        phrase, self.vocabulary, scorer=fuzz.ratio, score_cutoff=INGREDIENT_MATCH
                    )
                    hit = best[0] if best else None
                else:
                    hit = None
                if hit:
                    found.add(hit)
                    used.update(span)
        return found

    # ---- deciding ----

    def match(self, texts: List[str]) -> MatchResult:
        """texts: several readings (OCR attempts) of the same photo."""
        texts = [t for t in texts if t and t.strip()]
        if not texts:
            return MatchResult("no_match", [], "No text could be read from the photo.")

        windows: Set[str] = set()
        ingredient_votes: Counter = Counter()
        strength_votes: Counter = Counter()
        for text in texts:
            windows |= self._windows(name_tokens(text), 5)
            ingredient_votes.update(self.read_ingredients(text))
            strength_votes.update(set(strengths_in(text)))
        windows = {w for w in windows if len(w) >= 2 or w.isdigit()}
        ingredients = set(ingredient_votes)
        by_length = defaultdict(list)
        for w in windows:
            by_length[len(w)].append(w)

        scored = []
        for med in self.medicines:
            name = self._similarity(med.name_key, windows, by_length)
            brand = self._similarity(med.brand_key, windows, by_length)
            if max(name, brand) < NAME_POSSIBLE:
                continue
            read = [k for k in med.ingredients if k in ingredients]
            missing = [k for k in med.ingredients if k not in ingredients]
            other = sorted(ingredients - set(med.ingredients))
            known = [s for s in med.ingredients.values() if s]
            strengths_ok = bool(known) and all(strength_votes[s] for s in known)
            total = max(len(med.ingredients), 1)
            score = (
                0.5 * max(name, brand * 0.9)
                + 25 * len(read) / total
                + (15 if strengths_ok else 0)
                + (10 if not other else 0)
            )
            scored.append((score, name, brand, med, Candidate(
                medicine_id=med.medicine_id,
                product_name=med.product_name,
                score=round(score, 1),
                name_read=name >= NAME_MATCH and self._numbers_agree(med.name_key, windows),
                ingredients_read=read,
                ingredients_missing=missing,
                other_ingredients_read=other,
                strengths_read=strengths_ok,
            )))

        scored = [s for s in scored if s[0] >= MIN_POSSIBLE_SCORE]
        if not scored:
            return MatchResult("no_match", [], "This medicine is not in the Ayuva database, or its name could not be read.")

        scored.sort(key=lambda s: (-s[0], -len(s[3].name_key)))
        possible = [c for *_, c in scored[:MAX_POSSIBLE]]

        complete = [
            (med, c) for *_, med, c in scored
            if c.name_read and not c.ingredients_missing and not c.other_ingredients_read and c.strengths_read
        ]
        # The name read best wins: a label saying "Razel-F 10" is close to
        # "Razel 10" too, and a longer name wins a tie ("Pan D" over "Pan").
        def named_better(name, med):
            return any(
                o.signature != med.signature
                and (max(n, b) > name or (n == name and len(o.name_key) > len(med.name_key) and med.brand_key in o.name_key))
                for _, n, b, o, _ in scored
            )
        complete = [(med, c, name) for _, name, _, med, c in scored if any(c is k for _, k in complete)]
        complete = [(med, c) for med, c, name in complete if not named_better(name, med)]
        if not complete:
            return MatchResult("possible", possible, "The full name, ingredients and strength could not all be read.")
        if len({med.signature for med, _ in complete}) > 1:
            return MatchResult("possible", possible, "More than one medicine fits this label.")

        med, winner = complete[0]
        doubt = self._strength_doubt(med, strength_votes)
        if doubt:
            return MatchResult("possible", possible, doubt)
        return MatchResult("match", [winner], "Name, ingredients and strength were all read.")

    @staticmethod
    def _similarity(key: str, windows: Set[str], by_length) -> float:
        if len(key) < 2:
            return 0.0
        if key in windows:
            return 100.0
        if len(key) < 4:  # short names must be read exactly
            return 0.0
        best = 0.0
        for length in range(len(key) - 1, len(key) + 2):
            hit = process.extractOne(key, by_length.get(length, ()), scorer=fuzz.ratio, score_cutoff=NAME_POSSIBLE)
            if hit:
                best = max(best, hit[1])
        return best

    @staticmethod
    def _numbers_agree(name_key: str, windows: Set[str]) -> bool:
        """Numbers in a name ("650") must be read exactly, never approximately."""
        return all(n in windows for n in re.findall(r"\d+(?:\.\d+)?", name_key))

    def _strength_doubt(self, med: Medicine, votes: Counter) -> Optional[str]:
        for other in self.medicines:
            if other.brand_key != med.brand_key or set(other.ingredients) != set(med.ingredients):
                continue
            for key, mine in med.ingredients.items():
                theirs = other.ingredients[key]
                if not mine or not theirs or mine == theirs or mine[1] != theirs[1]:
                    continue
                ratio = max(mine[0], theirs[0]) / min(mine[0], theirs[0])
                if abs(ratio - 10) < 1e-6:
                    return "This medicine is sold in strengths that differ only by a decimal point."
                if votes[theirs] * 2 >= votes[mine]:
                    return "Two different strengths were read from the label."
        return None


def load_extra_ingredients() -> List[str]:
    with open(VOCABULARY_PATH, encoding="utf-8") as f:
        return json.load(f)["ingredients"]


def load_matcher(conn) -> LabelMatcher:
    rows = conn.execute(
        "SELECT medicine_id, brand_name, product_name, generic_composition FROM medicines"
    ).fetchall()
    return LabelMatcher([tuple(r) for r in rows], load_extra_ingredients())
