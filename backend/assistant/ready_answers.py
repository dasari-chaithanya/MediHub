"""
Answers to common questions, written by hand from the guidelines and shown at once.

The language model takes about a minute on a laptop, and it can drop a condition that matters ("if
you sweat a lot, just avoid salty food"). So the questions people are likely to ask have a fixed
answer: one direct sentence, then the details. Everything else still goes to the model.
No doctor has reviewed the wording. test_assistant.py checks that every source phrase is in the guidelines.
"""
import re
from typing import Any, Dict, List, Optional

from assistant import first_aid

_DENGUE = r"\bdengue\b"
_BP = r"\b(blood pressure|bp|hypertension)\b"
_HEP_B = r"\bhep(atitis)?[ -]?b\b"
_SPREAD = r"\b(spread\w*|transmit\w*|transmission|contagious|catch|caught|pass(es|ed)?)\b"
_MAY_I = r"\b(can|should|is|does|do|may|shall|must|good|ok(ay)?|help\w*)\b"
_BITE = rf"(?=.*\b{first_aid._ANIMAL}\b)(?=.*\b(bite|bites|bit|bitten|scratch\w*)\b)"
_SNAKE = r"(?=.*\bsnake)(?=.*\b(bit|bite|bites|bitten|snakebites?)\b)"
_BURN = rf"(?=.*\b{first_aid._BURN}\b(?!.{{0,15}}\b(calor\w*|fat|weight)\b))"

# These change the answer, so the question goes to the model unless the entry allows the word
_SPECIAL = re.compile(
    r"\b(pregnan\w*|child(ren)?|bab(y|ies)|infants?|newborns?|kids?|son|daughter|toddler|years? old|breast ?feed\w*"
    r"|diabet\w*|kidneys?|heart|liver)\b", re.I)

# The first one that matches is used. "sources" are written as in first_aid.py.
# "steps" names the first-aid steps to show below the answer.
ANSWERS: List[Dict[str, Any]] = [
    # ---- Dengue ----
    {
        "asked": rf"(?=.*{_DENGUE})(?=.*\b((warning|danger|serious|severe|bad) (signs?|symptoms?)|when\b.*\b(hospital|doctor|serious|dangerous|worry)))",
        "allows": r"child(ren)?|kids?|son|daughter",
        "answer": "Get medical help at once if someone with dengue has any of these signs, even if the fever has gone down.",
        "points": [
            "Getting worse, or not getting better, when the fever goes down",
            "Severe stomach pain",
            "Vomiting more than three times a day",
            "Being very drowsy, restless, irritable or confused",
            "Little or no urine for 4 to 6 hours",
            "Any bleeding, such as bleeding while brushing teeth or very heavy periods",
            "Black, tar-like stools, blood in vomit, or dark urine",
            "Pale, cold hands and feet",
        ],
        "sources": [("Dengue care", "Pale, cold extremities"), ("Dengue care", "experiences any warning sign when there is no fever")],
    },
    {
        "asked": rf"(?=.*{_DENGUE})(?=.*\b(symptoms?|signs?)\b)",
        "not_asked": r"\b(treat\w*|vs|versus|or|differ\w*|malaria|chikungunya|zika)\b",
        "answer": "Dengue usually starts with fever, headache, pain behind the eyes, and muscle and joint pain.",
        "points": [
            "A rash or some bleeding can also appear. The illness usually lasts 3 to 7 days.",
            "Most people recover without problems, but the danger can start when the fever goes down.",
            "Get medical help at once for severe stomach pain, repeated vomiting, bleeding, confusion, very little urine, or cold hands and feet.",
        ],
        "sources": [("Dengue care", "pain behind the eyes"), ("Dengue care", "Pale, cold extremities"),
                    ("Dengue care", "Settling of fever may not be a sign")],
    },
    {
        "asked": rf"(?=.*{_DENGUE})(?=.*\b(ibuprofen|brufen|combiflam|aspirin|disprin|ecosprin|diclofenac|voveran|mefenamic|meftal|nsaids?|pain ?killers?)\b)",
        "allows": r"child(ren)?|kids?|son|daughter",
        "answer": "No. Don't take ibuprofen, aspirin, diclofenac or similar painkillers for dengue. They can cause serious bleeding.",
        "points": [
            "For fever, the guideline advises only paracetamol. Ask a doctor or pharmacist for the right dose.",
            "If you already take aspirin, clopidogrel, warfarin or steroids for another illness, talk to your doctor right away.",
        ],
        "sources": [("Dengue care", "Do not use other pain relievers"), ("Dengue care", "take only paracetamol"),
                    ("Dengue care", "warfarin, aspirin, clopidogrel")],
    },
    {
        "asked": rf"(?=.*{_DENGUE})(?=.*\b(paracetamol|dolo|crocin|calpol|(what|which)\b.*\b(tablets?|medicines?))\b)",
        "allows": r"child(ren)?|kids?|son|daughter",
        "not_asked": r"\b(how (many|much|often)|dos(e|es|age)|cure\w*|enough|why)\b",
        "answer": "Paracetamol is the only fever medicine the guideline advises for dengue.",
        "points": [
            "Ask a doctor or pharmacist for the right dose. It may not bring the fever all the way down.",
            "Don't take ibuprofen, diclofenac or similar painkillers. They can cause serious bleeding.",
        ],
        "sources": [("Dengue care", "take only paracetamol"), ("Dengue care", "Do not use other pain relievers")],
    },
    {
        "asked": rf"(?=.*{_DENGUE})(?=.*\b(water|drink\w*|fluids?|ors|juice|coconut|hydrat\w*)\b)",
        "allows": r"child(ren)?|kids?|son|daughter",
        "not_asked": r"\b(milk|alcohol|coffee|tea|papaya|giloy|spread\w*|breed\w*|mosquito\w*|stagnant|cure\w*)\b",
        "answer": "An adult with dengue should drink about 200 ml every hour, except at night.",
        "points": [
            "A child needs 3 to 5 ml for each kg of body weight every hour. For a child of 10 kg, that is 30 to 50 ml.",
            "Choose ORS, coconut water, fruit juice, kanji (rice water) or soup. Avoid plain water, because it can upset the balance of salts in the body.",
            "Small amounts taken often are fine.",
            "Go to a hospital if there is a lot of vomiting or diarrhoea. Fluids through a vein may be needed.",
        ],
        "sources": [("Dengue care", "recommended intake is 200 mL/hour"), ("Dengue care", "in small amounts more frequently")],
    },
    {
        "asked": rf"(?=.*{_DENGUE})(?=.*\b(eat|foods?|diet)\b)",
        "not_asked": r"\b(papaya|giloy|lea(f|ves)|milk|eggs?|chicken|meat|kiwi|cure\w*|platelets?)\b",
        "answer": "No special diet is needed in dengue. Eat light, nutritious food if you feel hungry.",
        "points": [
            "Don't force food if there is no appetite. Drinking enough matters more: ORS, coconut water, fruit juice, milk or soup, not plain water.",
            "Avoid red, brown or black food and drinks. They can be mistaken for blood in vomit or stools.",
            "Rest, and avoid tiring work.",
        ],
        "sources": [("Dengue care", "light and nutritious food"), ("Dengue care", "forced feeding should be avoided")],
    },
    # ---- High blood pressure ----
    {
        "asked": rf"(?=.*{_BP})(?=.*\b(normal|ideal|healthy) (blood pressure|bp|range|reading|level)\b)|\bwhat should (my |your |the |a )?(blood pressure|bp) be\b",
        "not_asked": r"\b(low|tablets?|medicines?|food|diet)\b",
        "answer": "Normal blood pressure is about 130/80. A lower reading can be normal too.",
        "points": [
            "The first number is the pressure when the heart pumps. The second is the pressure when it fills.",
            "It is too high when it stays above 140 for the first number, or above 90 for the second.",
        ],
        "sources": [("High blood", "normal blood pressure is 130 systolic"), ("High blood", "persistently above a systolic of 140mm")],
    },
    {
        "asked": rf"(?=.*{_BP})(?=.*\b(too high|how high|(what|which)\b.*\b(is|counts?|considered|called)\b.*\bhigh)\b)",
        "not_asked": r"\b(why|causes?|symptoms?|tablets?|medicines?|food|diet|lower|reduce|treat\w*)\b",
        "answer": "Blood pressure is too high when it stays above 140/90 on at least two checks, done 1 to 4 weeks apart.",
        "points": [
            "Either number counts: above 140 for the first, or above 90 for the second. About 130/80 is normal.",
            "Above 180/120 is dangerous. Go to a hospital, and call 112 if there is also chest pain, breathlessness, confusion or weakness on one side.",
            "High blood pressure often has no symptoms, so the only way to know is to measure it.",
        ],
        "sources": [("High blood", "persistently above a systolic of 140mm"), ("High blood", "normal blood pressure is 130 systolic"),
                    ("High blood", "shortness of breath), and hypertensive"), ("High blood", "The only way to check blood pressure")],
    },
    {
        "asked": rf"(?=.*{_BP})(?=.*\b(how (often|many times|frequently)|when)\b)(?=.*\b(check\w*|measur\w*|test\w*)\b)",
        "allows": r"diabet\w*",
        "answer": "Every adult should have their blood pressure checked every 2 years.",
        "points": [
            "Check it once a year if you are overweight, have diabetes, exercise little, smoke, drink alcohol, or have family members with high blood pressure.",
            "A nurse or health worker at a health centre can check it. You don't need to see a doctor for that.",
        ],
        "sources": [("High blood", "checked every 2 years")],
    },
    {
        "asked": rf"(?=.*{_BP})(?=.*\b(tablets?|medicines?|medication|pills?)\b)(?=.*\b(for ?ever|life ?long|whole life|for life|all my life|how long|always|cure\w*)\b)",
        "answer": "Blood pressure tablets work only while you take them. They don't cure it, so you may need them for life.",
        "points": [
            "Take them regularly, and don't stop without asking your doctor.",
            "Once your blood pressure is under control, see the doctor every 6 months. Until then, it may be once a month.",
            "If you get side effects, the doctor can choose a different tablet.",
        ],
        "sources": [("High blood", "not stop them without asking your doctor"), ("High blood", "once in 6 months"),
                    ("High blood", "Medications may have to be taken lifelong")],
    },
    {
        "asked": rf"(?=.*{_BP})(?=.*\b(eat\w*|foods?|diet|salt|fruits?|vegetables?)\b)(?=.*\b(what|which|how|best|good|avoid|should)\b)",
        "not_asked": r"\b(low (bp|blood)|is low|too low|tablets?|medicines?)\b",
        "answer": "With high blood pressure, eat less salt and fatty food, and more vegetables and fish.",
        "points": [
            "Halve the salt you add when cooking. If you work hard and sweat a lot, just avoid salty food instead.",
            "Avoid oily or fried food and fatty meat. Take the skin off chicken.",
            "Have no more than 2 glasses of coffee a day, and don't drink too much alcohol.",
        ],
        "sources": [("High blood", "If you work hard and sweat a lot")],
    },
    {
        "asked": rf"(?=.*{_BP})(?=.*\b(low(er|ering)?|reduc\w*|control\w*|bring down|manag\w*|decreas\w*)\b)(?=.*\b(how|what|ways?|without|natural\w*|tips?|help)\b)",
        "not_asked": r"\b(low (bp|blood)|is low|too low|(which|what) (tablets?|medicines?|drugs?)|immediately|instantly|quickly|fast|right now|emergency|at once)\b",
        "answer": "Less salt, daily exercise, no smoking and losing extra weight can lower it.",
        "points": [
            "Halve the salt you add when cooking. If you work hard and sweat a lot, just avoid salty food instead.",
            "If your day has no hard physical work, exercise for at least 30 minutes a day, enough to make you a little short of breath.",
            "If you are overweight, losing even 5 kg over 6 months can help.",
            "Stop smoking, and don't drink too much alcohol. Have no more than 2 glasses of coffee a day.",
            "Eat more vegetables and fish, and less oily, fried and fatty food.",
            "If a doctor has given you tablets, keep taking them. At 160/100 or higher, tablets are needed too.",
        ],
        "sources": [("High blood", "even 5 kg over 6 months"), ("High blood", "If you work hard and sweat a lot"),
                    ("High blood", "not stop them without asking your doctor")],
    },
    # ---- Viral hepatitis ----
    {
        "asked": rf"(?=.*{_HEP_B})(?=.*\bbreast ?-?feed\w*)",
        "allows": r"bab(y|ies)|child(ren)?|newborns?|infants?|breast ?feed\w*",
        "answer": "Yes. A mother with hepatitis B can breastfeed, unless the nipple or the skin around it has an oozing wound or sore.",
        "points": [
            "The baby should get the first hepatitis B vaccine as soon as possible after birth, ideally within 24 hours.",
            "The baby then needs three more doses. Together they protect best against getting hepatitis B from the mother.",
        ],
        "sources": [("Viral hepatitis", "may breast feed her baby"), ("Viral hepatitis", "ideally within 24 hours")],
    },
    {
        "asked": rf"(?=.*{_HEP_B})(?=.*\b(vaccin\w*|birth dose)\b)(?=.*\b(bab(y|ies)|newborns?|infants?|birth)\b)",
        "allows": r"bab(y|ies)|child(ren)?|newborns?|infants?",
        "answer": "A baby should get the first hepatitis B vaccine as soon as possible after birth, ideally within 24 hours.",
        "points": [
            "If that dose was missed, it should still be given as soon as possible.",
            "Three more doses of a vaccine that covers hepatitis B must follow.",
        ],
        "sources": [("Viral hepatitis", "ideally within 24 hours")],
    },
    {
        "asked": rf"(?=.*{_HEP_B})(?=.*{_SPREAD})(?=.*\b(how|ways?|causes?)\b)",
        "not_asked": r"\bb? ?(and|or|,) ?(hep\w* )?[ace]\b|\b(prevent\w*|stop|avoid|touch\w*|foods?|eat\w*|kiss\w*|hug\w*|shar(e|ing)|mosquito\w*|treat\w*)\b",
        "answer": "Hepatitis B spreads through infected blood, through sex, and from a mother to her baby around birth.",
        "points": [
            "Where it is common, most people get it at birth or as young children.",
            "It can also enter through broken skin, such as from a needle that has infected blood on it.",
            "Vaccinating a baby within 24 hours of birth, followed by three more doses, protects it from the mother's infection.",
        ],
        "sources": [("Viral hepatitis", "percutaneous transmission also contribute"), ("Viral hepatitis", "blood borne types"),
                    ("Viral hepatitis", "ideally within 24 hours")],
    },
    {
        "asked": rf"(?=.*\bhep(atitis)?[ -]?c\b)(?=.*{_SPREAD})(?=.*\b(how|ways?|causes?)\b)",
        "not_asked": r"\b(prevent\w*|stop|avoid|touch\w*|foods?|eat\w*|kiss\w*|hug\w*|shar(e|ing)|mosquito\w*|treat\w*)\b",
        "answer": "Hepatitis C spreads mostly through infected blood: used needles and syringes, or infected blood given to a patient.",
        "points": ["It spreads through sex less often.", "A mother can pass it to her baby. This happens in about 4 to 8 of every 100 births."],
        "sources": [("Viral hepatitis", "infected syringes and needles")],
    },
    {
        "asked": rf"(?=.*\bhep(atitis)?[ -]?(a|e)\b)(?=.*{_SPREAD})(?=.*\b(how|ways?|causes?)\b)",
        "not_asked": r"\bhep(atitis)?[ -]?[bc]\b|\b(prevent\w*|stop|avoid|touch\w*|kiss\w*|mosquito\w*|treat\w*)\b",
        "answer": "Hepatitis A and E spread when germs from an infected person's stool get into the mouth, usually through dirty water, food or hands.",
        "points": [
            "Poor hygiene and crowding help hepatitis A spread from person to person.",
            "Hepatitis E is more dangerous in pregnancy. A pregnant woman with jaundice should see a doctor right away.",
        ],
        "sources": [("Viral hepatitis", "almost exclusively by the fecal-oral route"), ("Viral hepatitis", "enhanced by poor personal hygiene"),
                    ("Viral hepatitis", "almost exclusively by the fecal oral route"), ("Viral hepatitis", "higher in pregnant women")],
    },
    # ---- Malaria ----
    {
        "asked": r"(?=.*\bmalaria\b)(?=.*\b(chloroquine|medicines?|drugs?|tablets?|treated|treatment|treat|cure\w*)\b)",
        "not_asked": r"\b(prevent\w*|severe|avoid|travel\w*|vaccin\w*|side effects?|resist\w*)\b",
        "answer": "It depends on the type of malaria, which a blood test shows. Chloroquine is used for one type, not for the other.",
        "points": [
            "Vivax malaria: chloroquine together with primaquine.",
            "Falciparum malaria: a combination called ACT, because chloroquine often no longer works against it in India.",
            "Don't choose tablets yourself. Pregnant women, babies under 1 year and people with G6PD deficiency must not take primaquine.",
            "Go to a hospital at once for confusion, drowsiness, extreme weakness or fits.",
        ],
        "sources": [("Malaria", "Positive for P. vivax CQ if not already given"), ("Malaria", "resistant to chloroquine in India"),
                    ("Malaria", "individuals with G6PD deficiency"), ("Malaria", "children under 1 year"),
                    ("Malaria", "extreme weakness (prostration)")],
    },
    {
        "asked": r"(?=.*\bmalaria\b)(?=.*\b(symptoms?|signs?)\b)",
        "not_asked": r"\b(treat\w*|vs|versus|or|differ\w*|dengue|chikungunya)\b",
        "answer": "Malaria usually causes fever, shivering, headache, body ache, tiredness, poor appetite and nausea.",
        "points": [
            "Only a blood test can confirm it, so get tested if you have a fever that could be malaria.",
            "Go to a hospital at once for confusion, drowsiness, extreme weakness or fits. Malaria can turn dangerous within 12 to 24 hours.",
        ],
        "sources": [("Malaria", "fever, rigors, headache"), ("Malaria", "all fever cases should be suspected of malaria"),
                    ("Malaria", "extreme weakness (prostration)")],
    },
    {
        "asked": r"(?=.*\bmalaria\b)(?=.*\b(prevent\w*|avoid getting|protect\w*)\b)",
        "not_asked": r"\b(tablets?|medicines?|vaccin\w*|travel\w*)\b",
        "is_prevention": True,
        "answer": "Use a mosquito net regularly, ideally one treated with insecticide. It is the best way to prevent malaria.",
        "points": [],
        "sources": [("Malaria", "best way to prevent malaria")],
    },
    # ---- Animal bites ----
    {
        "asked": rf"{_BITE}(?=.*\b(chill?i\w*|turmeric|haldi|oil|lime|salt|herbs?|soil|chalk|coffee|toothpaste)\b)",
        "allows": r"child(ren)?|kids?|son|daughter",
        "answer": "No. Don't put chilli, turmeric, oil, lime, salt or herbs on an animal bite. They damage the wound.",
        "points": ["If something is already on it, wash it off gently with soap and plenty of running water."],
        "sources": [("Rabies", "unnecessary and damaging")],
        "steps": "animal_bite",
    },
    {
        "asked": rf"{_BITE}(?=.*\bvaccinated (dog|cat|pet|animal|puppy|kitten)|.*\b(dog|cat|pet|animal|puppy|kitten) (is|was|has been|already) vaccinated)",
        "allows": r"child(ren)?|kids?|son|daughter|pregnan\w*",
        "answer": "Yes, see a doctor right away even if the animal is vaccinated. A vaccinated dog or cat can still pass on rabies.",
        "points": ["Take the animal's vaccination papers with you, so the doctor can decide about the injections."],
        "sources": [("Rabies", "vaccinated animals can also do so")],
        "steps": "animal_bite",
    },
    {
        "asked": rf"({_BITE}|(?=.*\b(anti-?)?rabies\b))(?=.*\bhow many\b(?! (days|hours)))(?=.*\b(vaccin\w*|injections?|doses?|shots?)\b)",
        "allows": r"child(ren)?|kids?|son|daughter|pregnan\w*",
        "not_asked": r"\b(does|do|should|for) (my|our|a|the) (dog|cat|pet|puppy|kitten)\b",
        "answer": "You usually need 4 or 5 visits over 28 days. The clinic decides which plan you get.",
        "points": [
            "Injections in the muscle: one on days 0, 3, 7, 14 and 28.",
            "Injections in the skin: two on each of days 0, 3, 7 and 28.",
            "Day 0 is the day of the first injection. Start right after the bite, and don't miss a visit.",
            "A severe bite also needs a rabies serum (antibodies) at the wound.",
        ],
        "sources": [("Rabies", "one dose each given on days 0, 3, 7, 14 and 28"), ("Rabies", "on days 0, 3, 7 and 28"),
                    ("Rabies", "combined antirabies serum and vaccine")],
    },
    {
        "asked": rf"{_BITE}(?=.*\b(vaccin\w*|injections?|shots?|rabies)\b)(?=.*\b(need\w*|should|must|necessary|required|have to|get|take|safe)\b)",
        "allows": r"child(ren)?|kids?|son|daughter|bab(y|ies)|pregnan\w*|breast ?feed\w*",
        "not_asked": r"\bbats?\b|\b(side effects?|where|which|cost|price|how (long|soon|many|much))\b",
        "answer": "Yes. See a doctor right away to start the rabies vaccine. Rabies can be prevented, but it is almost always fatal once it develops.",
        "points": [
            "Even a small scratch that doesn't bleed needs the vaccine. A lick on unbroken skin doesn't.",
            "If the bite bled, or the animal licked broken skin, you also need a rabies serum (antibodies).",
            "The vaccine is safe in pregnancy and while breastfeeding.",
        ],
        "sources": [("Rabies", "Minor scratches or abrasions without bleeding"), ("Rabies", "should be started immediately after the bite"),
                    ("Rabies", "does not have any adverse effect on pregnant")],
        "steps": "animal_bite",
    },
    # ---- Snakebite and burns ----
    {
        "asked": rf"{_SNAKE}(?=.*\b(tie|tying|tight\w*|rope|cloth|tourniquet|bandage)\b)(?=.*{_MAY_I})",
        "allows": r"child(ren)?|kids?|son|daughter",
        "not_asked": r"\b(tied|already|remove|untie|loosen)\b",
        "answer": "No. Don't tie a rope, cloth or anything tight above a snakebite, and don't block the blood flow.",
        "points": [],
        "sources": [],
        "steps": "snakebite",
    },
    {
        "asked": rf"{_SNAKE}(?=.*\b(cut|cutting|suck\w*|ice|wash\w*)\b)(?=.*{_MAY_I})",
        "allows": r"child(ren)?|kids?|son|daughter",
        "not_asked": r"\b(a|an|deep|small|big) cut\b",
        "answer": "No. Don't cut, suck, wash or put ice on a snakebite.",
        "points": [],
        "sources": [],
        "steps": "snakebite",
    },
    {
        "asked": rf"{_BURN}(?=.*\b(ice|ice-?cold|frozen)\b)(?=.*{_MAY_I})",
        "allows": r"child(ren)?|kids?|son|daughter",
        "not_asked": r"\belectr\w*",
        "answer": "No. Don't use ice or ice-cold water on a burn. Use normal running water.",
        "points": [],
        "sources": [],
        "steps": "burn",
    },
    {
        "asked": rf"{_BURN}(?=.*\b(toothpaste|colgate|butter|ghee|oil|turmeric|haldi|honey|eggs?|curd|flour|ink|potato|cream|ointment|aloe\w*|burnol)\b)(?=.*{_MAY_I})",
        "allows": r"child(ren)?|kids?|son|daughter",
        "not_asked": r"\belectr\w*|\b(scars?|marks?|healed)\b|\b(hot|boiling) (oil|ghee|curd|butter)\b|\b(by|with|from) (hot |boiling )?(oil|ghee)\b|\b(oil|ghee) burns?\b",
        "answer": "No. Don't put toothpaste, butter, ghee, cream or anything else on a burn. Cool it with running water instead.",
        "points": [],
        "sources": [],
        "steps": "burn",
    },
]
_PREVENTION = re.compile(r"\bprevent\w*", re.I)


def find(question: str) -> Optional[Dict[str, Any]]:
    """The ready answer to this question, or None."""
    is_prevention = bool(_PREVENTION.search(question))
    for entry in ANSWERS:
        if is_prevention and not entry.get("is_prevention"):
            continue
        if not re.search(entry["asked"], question, re.I) or re.search(entry.get("not_asked", r"(?!)"), question, re.I):
            continue
        others = re.sub(rf"\b({entry['allows']})\b", " ", question, flags=re.I) if "allows" in entry else question
        if not _SPECIAL.search(others):
            return entry
    return None


def first_steps(entry: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The first-aid steps to show below a ready answer, or None."""
    return next((steps for steps in first_aid.STEPS if steps["topic"] == entry.get("steps")), None)
