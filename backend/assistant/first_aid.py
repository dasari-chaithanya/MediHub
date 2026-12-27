"""
First-aid steps that are shown at once, before the language model has written anything.

In an emergency nobody should wait a minute for an answer, and a small model can leave out the step
that matters most (it once answered "my cat scratched me" without "wash the wound"). So these steps
are fixed, reworded in simple English from the guideline passages found by the phrases in "sources".
test_assistant.py checks that every phrase is still in the guidelines.
"""
import re
from typing import Any, Dict, List, Optional

from assistant.safety import SPLASHED

_ANIMAL = r"(dog|puppy|cat|kitten|monkey|animal|bat|mongoose|jackal|fox)s?"
_BITTEN = r"(bite|bites|bit|bitten|scratch\w*)"
_BURN = r"(burn|burns|burnt|burned|scald\w*)"
_CHEMICAL = r"(acid(?! reflux)|chemicals?|bleach|harpic|phenyle?|cleaner|caustic\w*|chuna|detergent|sanitizer|petrol)"
_WOUND = r"(cut|cuts|wound\w*|injur\w*|accident|knife|glass|heav\w*|a lot|lots?|badly|stop\w*)"

# The first one that matches is used. "sources" are (start of the title, a phrase in the passage);
# the numbers after each step point to them.
STEPS: List[Dict[str, Any]] = [
    {
        "topic": "electric_shock",
        "asked": rf"\belectr\w*\b.*\b(shock\w*|{_BURN})\b|\b{_BURN}\b.*\belectr\w*|\belectrocut\w*|\b(got|getting) (a )?(current )?shock\b|\bcurrent shock\w*|\bshock from (current|switch|wire)\b",
        "title": "Electric shock: do this first",
        "sources": [("Burn injuries", "wooden scale or rod")],
        "steps": [
            ("Switch off the main power first.", [1]),
            ("Do not touch or pull the person with your hands. You can get a shock too.", [1]),
            ("If you must move them away from the electricity, push them with a wooden stick or rod.", [1]),
            ("Take them to a hospital quickly.", [1]),
        ],
    },
    {
        "topic": "snakebite",
        "asked": rf"\bsnake\w*\b.*\b{_BITTEN}\b|\b{_BITTEN}\b.*\bsnake\w*|\bsnakebites?\b",
        "title": "Snakebite: do this first",
        "sources": [("Snakebite", "Seek medical help right away"), ("Snakebite", "Do NOT cut into snakebite")],
        "steps": [
            ("Call an ambulance (108) and get to a hospital right away.", [1]),
            ("Keep the person calm and still, with the bitten part below the heart.", [1]),
            ("Take off rings and anything tight, because the area may swell.", [1]),
            ("Do not tie a rope or tight cloth (tourniquet) above the bite.", [2]),
            ("Do not cut the bite, suck it, wash it or put ice on it.", [2]),
            ("Do not give anything by mouth.", [2]),
        ],
    },
    {
        "topic": "animal_bite",
        "asked": rf"\b{_ANIMAL}\b.*\b{_BITTEN}\b|\b{_BITTEN}\b.*\b{_ANIMAL}\b",
        "title": "Animal bite or scratch: do this first",
        "sources": [("Rabies", "nearest antirabies clinic"), ("Rabies", "If soap and detergent are not")],
        "steps": [
            ("Wash the wound right away with plenty of soap and running water. If there is no soap, use running water.", [1, 2]),
            ("Do not put chilli, oil, lime, herbs, soil or anything else that irritates on it.", [1, 2]),
            ("Do not put a dressing on it or get it stitched.", [1]),
            ("Go to a doctor or the nearest anti-rabies clinic now. Do not wait to see if the animal gets sick.", [1]),
        ],
    },
    {
        "topic": "chemical",
        "asked": rf"{SPLASHED}|\b{_BURN}\b.*\b{_CHEMICAL}\b|\b{_CHEMICAL}\b.*\b{_BURN}\b|\bacid attack\b",
        "not_asked": r"\b(pepper|chilli|soap)\b",
        "title": "Chemical on the skin or in the eye: do this first",
        "sources": [("Burn injuries", "at least half to one hour"), ("Burn injuries", "Do not try to neutralize the chemical")],
        "links": [("Acid and chemical burns (NHS, United Kingdom)", "https://www.nhs.uk/conditions/acid-and-chemical-burns/"),
                  ("Eye injuries (NHS, United Kingdom)", "https://www.nhs.uk/conditions/eye-injuries/")],
        "steps": [
            ("Rinse at once with a lot of clean running water, for at least half an hour. Keep the water away from the eyes, nose and mouth, "
             "unless the chemical is in them.", [1, 2]),
            ("If it is in the eye, keep running clean water that isn't hot over the eyeball until you get help.", [1]),
            ("Take off clothes and jewellery that the chemical touched, without touching it yourself.", [2]),
            ("Do not put anything else on it to cancel the chemical. That can make the burn worse.", [2]),
            ("Go to a hospital now. Keep rinsing until help comes.", [1]),
        ],
    },
    {
        "topic": "burn",
        "asked": rf"\b{_BURN}\b(?!.{{0,15}}\b(calor\w*|fat|weight)\b)",
        "title": "Burn: do this first",
        "sources": [("Burn injuries", "running water or immersed in a bucket"), ("Burn injuries", "at least half to one hour")],
        "steps": [
            ("Hold the burnt part under running water, or in a bucket of water, for 10-15 minutes or until the burning pain stops.", [1]),
            ("If a chemical caused it, wash with a lot of running water for at least half an hour to one hour.", [2]),
            ("Do not use ice or ice-cold water.", [1]),
            ("Do not put anything else on the burn.", [1]),
            ("Cover it with a clean cloth and go to the nearest medical centre.", [1]),
        ],
    },
    {
        "topic": "choking",
        "asked": r"\bchok(e|es|ed|ing)\b|\bstuck in ((my|his|her|the|their) )?(throat|windpipe)\b",
        "title": "Choking: do this first",
        "sources": [("Basic Emergency Care", "unable to cough, not making sounds) use"), ("Basic Emergency Care", "Give five back blows"),
                    ("Basic Emergency Care", "Abdominal thrusts for choking adult")],
        "steps": [
            ("If they can cough or make sounds, keep them calm and tell them to keep coughing.", [1]),
            ("If they cannot cough or make sounds, call 112 and give back blows, or quick pushes on the belly "
             "(on the chest in late pregnancy).", [1, 3]),
            ("For a baby: lay them face down on your arm with the head low, and give 5 back blows between the shoulder "
             "blades. If it is still stuck, turn them over and give 5 chest pushes with two fingers, just below the "
             "nipple line. Repeat.", [2]),
            ("If they become unconscious, start CPR.", [1]),
        ],
    },
    {
        "topic": "seizure",
        "asked": r"\b(seizures?|convulsions?|epilep\w*)\b|\b(has|have|having|had|got|getting) (a )?fits?\b(?! (body|for|person))"
                 r"|\bfits\b(?=.*\b(stop\w*|com(e|es|ing)|came|start\w*|attack|fever|foam\w*|min(ute)?s?|again|happen\w*|now)\b)|^\W*fits\W*$",
        "title": "Seizure (fits): do this first",
        "sources": [("Basic Emergency Care", "the seizing person from falls")],
        "steps": [
            ("Protect them from falling and move hard or sharp things away.", [1]),
            ("Do not put anything in their mouth.", [1]),
            ("If they are not injured, turn them on their side.", [1]),
        ],
    },
    {
        "topic": "bleeding",
        "asked": rf"\bbleed\w*\b.*\b{_WOUND}\b|\b{_WOUND}\b.*\b(bleed\w*|blood)\b|\bblood\b.*\b(cut|cuts|wound\w*|injur\w*)\b",
        "not_asked": r"\b(period\w*|vagina\w*|pregnan\w*|labou?r|delivery|menstr\w*|gums?|nose|stools?|vomit\w*|urine|piles|dengue|internal)\b",
        "title": "Bleeding wound: do this first",
        "sources": [("Basic Emergency Care", "Verbalize to not remove the first dressing")],
        "steps": [
            ("Press firmly on the wound with gauze or another clean dressing, right where the blood comes from.", [1]),
            ("If it is on an arm or leg, raise it above the heart.", [1]),
            ("If blood soaks through, do not take the first dressing off. Put another on top and keep pressing.", [1]),
            ("When the bleeding stops, tie a bandage over it.", [1]),
            ("Call for help.", [1]),
        ],
    },
]
_PREVENTION = re.compile(r"\bprevent\w*|\bavoid (getting|being|a|snake)\b", re.I)


_WHAT_TO_DO = re.compile(
    r"\bwhat\b.{0,30}\b(do|done)\b|\bhow (do|to|can|should|must)\b.{0,25}\b(treat|stop|help|save|manage|handle|control)\b"
    r"|\bfirst[- ]aid\b|\bhelp\b", re.I)
_QUESTION = re.compile(
    r"\?|^\W*(is|are|do|does|did|will)\b|\b(what|how|why|when|where|which|who|can|could|should|must|need)\b", re.I)
_DETAIL = re.compile(r"\b(vaccin\w*|injections?|doses?|anti-?venom|tetanus|scars?|infect\w*|how (long|many|much|soon))\b", re.I)


def is_enough(question: str) -> bool:
    """
    True when the fixed steps already answer the question: "what do I do?", or just "a snake bit me".
    The model then isn't asked. It would only repeat them, or add things meant for trained staff.
    """
    if _DETAIL.search(question):
        return False
    return bool(_WHAT_TO_DO.search(question)) or not _QUESTION.search(question)


def find(question: str) -> Optional[Dict[str, Any]]:
    """The fixed steps for the emergency in the question, or None."""
    if _PREVENTION.search(question):
        return None
    for entry in STEPS:
        if re.search(entry["asked"], question, re.I) and not re.search(entry.get("not_asked", r"(?!)"), question, re.I):
            return entry
    return None
