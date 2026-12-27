"""
Greetings, and fixed answers to everyday problems such as fever, a cold or loose motions.

These are the things people type first, often in a few words ("i have fever what tablet to take").
They have the same form as ready_answers.py, except that "links" are web pages, read on
27 December 2026, because the stored guidelines hardly cover everyday problems.
No doctor has reviewed the wording. Doses are left to the pack or a doctor.
"""
import re
from typing import Any, Dict, List, Optional

_NHS = "NHS, United Kingdom"
_ABOUT = "a fever, a cough, a dog bite or high blood pressure"

_FRIEND = r"( (there|ayuva|buddy|bro|sir|madam|doctor|friend|dear|all|everyone|again))*"
_CHAT = [
    (rf"(hi+|hello+|hey+|namaste|namaskaram|good (morning|afternoon|evening)|yo){_FRIEND}( how are you)?",
     f"Hello! What health question can I help with? You can ask about things like {_ABOUT}."),
    (r"how are you( doing)?( today)?", "I'm ready to help. What health question do you have?"),
    (rf"(ok(ay)? )?(thanks?( you)?( so much| a lot| very much)?|got it|ok(ay)?|cool|nice|good|great|super){_FRIEND}",
     "You're welcome! Ask me anytime."),
    (rf"(bye|good ?bye|good night|see you){_FRIEND}", "Goodbye, and take care!"),
    (r"(hi |hello |hey )?(who|what) are you|what (can|do) you do( for me)?|how (can|do) you help( me)?|(can you )?help( me)?( please)?"
     r"|what (can|should) i ask( you)?|are you (a )?(real )?(doctor|human|ai|robot|bot)",
     f"I'm Ayuva's assistant. I can explain what to do for everyday problems, first aid and some illnesses, such as {_ABOUT}. "
     "I'm not a doctor, and I can't choose a dose for you."),
    (r"(i am|i m|im|i feel|i am feeling|i m feeling|feeling|not) (very |so )?(not )?(sick|ill|unwell|well|feeling well|feeling good|good)( today)?|my health is not good",
     "I'm sorry you're not feeling well. What bothers you most? For example: fever, cough, headache, stomach pain or vomiting."),
]

_FEVER_PAGE = (f"High temperature (fever) in adults ({_NHS})", "https://www.nhs.uk/symptoms/fever-in-adults/")
_FEVER_CHILD = (f"High temperature (fever) in children ({_NHS})", "https://www.nhs.uk/symptoms/fever-in-children/")
_PARACETAMOL = (f"Paracetamol for adults ({_NHS})", "https://www.nhs.uk/medicines/paracetamol-for-adults/")
_PARACETAMOL_CHILD = (f"Paracetamol for children ({_NHS})", "https://www.nhs.uk/medicines/paracetamol-for-children/")
_COLD = (f"Common cold ({_NHS})", "https://www.nhs.uk/conditions/common-cold/")
_COUGH = (f"Cough ({_NHS})", "https://www.nhs.uk/symptoms/cough/")
_THROAT = (f"Sore throat ({_NHS})", "https://www.nhs.uk/symptoms/sore-throat/")
_HEADACHE = (f"Headaches ({_NHS})", "https://www.nhs.uk/symptoms/headaches/")
_TENSION = (f"Tension headaches ({_NHS})", "https://www.nhs.uk/conditions/tension-headaches/")
_STOMACH_BUG = (f"Food poisoning ({_NHS})", "https://www.nhs.uk/conditions/food-poisoning/")
_DIARRHOEA = ("Diarrhoeal disease (WHO)", "https://www.who.int/news-room/fact-sheets/detail/diarrhoeal-disease")
_DRY = (f"Dehydration ({_NHS})", "https://www.nhs.uk/conditions/dehydration/")
_STOMACH = (f"Stomach ache ({_NHS})", "https://www.nhs.uk/symptoms/stomach-ache/")
_INDIGESTION = (f"Indigestion ({_NHS})", "https://www.nhs.uk/conditions/indigestion/")
_LOW_SUGAR = (f"Low blood sugar ({_NHS})", "https://www.nhs.uk/conditions/low-blood-sugar-hypoglycaemia/")

_CHILD = r"\b(child(ren)?|bab(y|ies)|infants?|newborns?|kids?|son|daughter|toddler|(\d+|one|two|three|four|five|six|seven|eight|nine|ten) (months?|m|years?|yrs?) old)\b"
_FEVER = r"\b(fever|feverish|high (body )?temperature)\b"
_LONG = (r"\b([3-9]|[1-9]\d|three|four|five|six|seven|eight|nine|ten|many|several) days?\b(?! ago i (had|got))|\b(weeks?|months?)\b")
_NO_TABLET_YET = "Don't take ibuprofen, Combiflam, diclofenac or aspirin until a doctor rules out dengue. They can cause serious bleeding."
_GO_NOW = ("Go to a hospital at once for bleeding, severe stomach pain, repeated vomiting, confusion, a stiff neck, fits or trouble breathing.")

# Shown below the call to 112. safety.danger_at_home says which one fits.
DANGER: Dict[Optional[str], Dict[str, Any]] = {
    "sugar": {
        "answer": "If the person is awake and can swallow, give something sugary now: fruit juice, a sugary soft drink or glucose.",
        "points": [
            "If they are unconscious, very sleepy or can't swallow, don't put anything in their mouth. Lay them on their side.",
            "Check the sugar again after 10 to 15 minutes. If it is still below 4 mmol/L (about 70 mg/dL), give sugar again.",
            "Stay with them, and take the medicine or insulin packet to the hospital. Their sugar can fall again.",
            "If this was on purpose, you don't have to face it alone. Call Tele-MANAS on 14416 at any time. It's free.",
        ],
        "links": [_LOW_SUGAR],
        "in_emergency": True,
    },
    "poison": {
        "answer": "Don't wait for symptoms. While you get help, don't try to make the person vomit, and don't give them anything to eat or drink.",
        "points": [
            "You can also call the poison helpline, free: 1800 116 117.",
            "Take the packet or bottle to the hospital, and tell them how much was taken and when.",
            "If the person is unconscious but breathing, lay them on their side. If they aren't breathing, start CPR.",
            "If this was on purpose, you don't have to face it alone. Call Tele-MANAS on 14416 at any time. It's free.",
        ],
        "links": [(f"Poisoning: treatment ({_NHS})", "https://www.nhs.uk/conditions/poisoning/treatment/"),
                  (f"Taking paracetamol ({_NHS})", "https://www.nhs.uk/medicines/paracetamol-for-adults/how-and-when-to-take-paracetamol-for-adults/")],
        "in_emergency": True,
    },
    "gas": {
        "answer": "Get everyone outside into fresh air now, and call 112 from there.",
        "points": [
            "Don't touch any switch, light a flame, or use your phone inside. A spark can start a fire.",
            "If you can do it quickly and safely on the way out, turn off the regulator and open the doors and windows.",
            "Don't go back in. Call your gas company's emergency number from outside.",
            "Anyone who feels dizzy, sick, weak, confused or breathless needs a hospital now.",
        ],
        "links": [(f"Carbon monoxide poisoning ({_NHS})", "https://www.nhs.uk/conditions/carbon-monoxide-poisoning/"),
                  ("Gas leak: what to do (Onmanorama)", "https://www.onmanorama.com/food/features/2025/10/27/gas-leak-emergency-procedure.html")],
        "in_emergency": True,
    },
}

_AGE = r"(\d{1,2} ?-?(days?|weeks?)|([0-2]|one|two|few) ?-?months?)"
_NEWBORN = rf"\b(new ?-?born|{_AGE} ?-?old|{_AGE} (baby|infant|son|daughter|child)|(baby|infant|son|daughter|child)( is| of)?( only| just)? {_AGE})\b"

ANSWERS: List[Dict[str, Any]] = [
    # ---- Fever and paracetamol ----
    {
        "asked": rf"(?=.*{_NEWBORN})(?=.*({_FEVER}|\bhot\b))",
        "not_asked": r"\b([3-9]|[1-9]\d) ?-?(months?|years?|yrs?)\b",
        "allows_child": True,
        "answer": "Take the baby to a doctor or hospital now. A fever in a baby under 3 months old needs a check at once.",
        "points": [
            "Don't give paracetamol or any other medicine unless the doctor tells you to.",
            "Keep breastfeeding, and don't wrap the baby in too many clothes.",
            "Call 112 for a fit, trouble breathing, blue or very pale skin, or if the baby is hard to wake or won't feed.",
        ],
        "links": [_FEVER_CHILD, _PARACETAMOL_CHILD],
        "in_emergency": True,
    },
    {
        "asked": rf"(?=.*{_CHILD})(?=.*{_FEVER})",
        "allows_child": True,
        "answer": "For a child's fever, give plenty to drink. If the child is uncomfortable, give children's paracetamol in the dose on the pack for their age.",
        "points": [
            "Go to a doctor at once if the baby is under 3 months old. Don't give a baby under 2 months any paracetamol yourself.",
            "Don't give aspirin or ibuprofen. Ibuprofen isn't safe if the fever could be dengue.",
            "Don't wrap the child in too many clothes. Keep breastfeeding as usual.",
            "See a doctor if the child won't drink, has a rash, passes little urine, or still has a fever after 3 days.",
            "Go to a hospital at once for a fit, trouble breathing, a stiff neck, cold hands and feet, or if the child is hard to wake.",
        ],
        "links": [_FEVER_CHILD, _PARACETAMOL_CHILD],
        "sources": [("Dengue care", "Do not use other pain relievers")],
    },
    {
        "asked": rf"(?=.*{_FEVER})(?=.*({_LONG}))",
        "answer": "See a doctor today. A fever that lasts 3 days or more needs a check, and often a blood test for malaria and dengue.",
        "points": [
            "Until then, you can take paracetamol (such as Dolo or Crocin) as the pack says, with at least 4 hours between doses.",
            _NO_TABLET_YET,
            "Rest, and drink plenty of fluids.",
            _GO_NOW,
        ],
        "links": [_COLD, _PARACETAMOL],
        "sources": [("Malaria", "all fever cases should be suspected of malaria"), ("Dengue care", "Do not use other pain relievers"),
                    ("Dengue care", "Pale, cold extremities")],
    },
    {
        "asked": rf"(?=.*{_FEVER})",
        "not_asked": r"\b(yellow|hay|rheumatic|scarlet|spread\w*|contagious|after (the |a )?(vaccin\w*|injection))\b",
        "answer": "For a fever, you can take paracetamol. Dolo, Crocin and Calpol are common brands. Follow the dose on the pack.",
        "points": [
            "Leave at least 4 hours between doses. Don't add another tablet that has paracetamol in it, such as many cold tablets.",
            "Ask a doctor first if you have liver or kidney disease, or drink a lot of alcohol.",
            _NO_TABLET_YET,
            "Rest, and drink plenty of fluids.",
            "See a doctor if the fever lasts 3 days or gets worse. A blood test can check for malaria and dengue.",
            _GO_NOW,
        ],
        "links": [_FEVER_PAGE, _PARACETAMOL],
        "sources": [("Malaria", "all fever cases should be suspected of malaria"), ("Dengue care", "Do not use other pain relievers"),
                    ("Dengue care", "Pale, cold extremities")],
    },
    {
        "asked": r"(?=.*\b(paracetamol|dolo|crocin|calpol)\b)(?=.*\b(used? (for|of)|uses|what is|what does|why)\b)",
        "answer": "Paracetamol (Dolo, Crocin, Calpol) brings down a fever and eases pain, such as a headache, toothache or sore throat.",
        "points": [
            "Follow the dose on the pack, with at least 4 hours between doses. Too much can be dangerous.",
            "Don't take it with another medicine that has paracetamol in it.",
            "Ask a doctor first if you have liver or kidney disease, or drink a lot of alcohol. See one if you still need it after 3 days.",
        ],
        "links": [_PARACETAMOL],
    },
    # ---- Cold, cough and throat ----
    {
        "asked": r"(?=.*\bantibiotics?\b)(?=.*\b(cold|flu|cough|sore throat|runny nose)\b)",
        "allows_child": True,
        "answer": "Usually no. Colds, and most coughs and sore throats, are caused by viruses, and antibiotics don't work on viruses.",
        "points": ["Take antibiotics only when a doctor prescribes them.",
                   "See a doctor for a fever that lasts more than 3 days, trouble breathing, chest pain, or if you keep getting worse."],
        "links": [_COLD, _THROAT],
    },
    {
        "asked": r"\bcough\w*\b(?=.*\bblood\b)|\bblood\b(?=.*\bcough\w*)",
        "answer": "See a doctor today if you cough up blood. Go to a hospital at once if there is a lot of blood or breathing is hard.",
        "points": ["The doctor may test you for TB. TB treatment is free at government health centres."],
        "links": [_COUGH, "TB"],
        "in_emergency": True,
    },
    {
        "asked": r"(?=.*\bcough\w*)(?=.*(\b(1[4-9]|[2-9]\d) days?\b|\b(two|three|four|2|3|4|many|several|few) weeks?\b|\bmonths?\b))",
        "allows_child": True,
        "answer": "See a doctor. A cough that lasts 2 weeks or more should be tested for TB. TB treatment is free at government health centres.",
        "points": ["Go sooner for blood when you cough, chest pain, trouble breathing or weight loss.",
                   "Cover your mouth when you cough."],
        "links": ["TB", _COUGH],
    },
    {
        "asked": r"\bcough\w*\b",
        "not_asked": r"\b(chok\w*|whooping|tb|tuberculosis)\b",
        "allows_child": True,
        "answer": "Most coughs get better by themselves. Rest, drink plenty of fluids, and try warm water with lemon and honey.",
        "points": [
            "Never give honey to a baby under 1 year old. Ask a doctor before giving a child any cough medicine.",
            "Antibiotics usually don't help.",
            "See a doctor if it lasts 2 weeks or more, because it could be TB.",
            "Go sooner for blood when you cough, chest pain, trouble breathing or weight loss.",
        ],
        "links": [_COUGH, "TB"],
    },
    {
        "asked": r"\bsore throat\b|\bthroat\b.*\b(pain\w*|sore|hurt\w*|infection|irritat\w*|itch\w*)\b|\b(pain\w*|sore|hurt\w*)\b.*\bthroat\b",
        "answer": "Gargle with warm salt water, drink plenty of water and eat soft food. Most sore throats get better by themselves within a week.",
        "points": [
            "For the pain, you can take paracetamol as the pack says.",
            "Antibiotics are usually not needed.",
            "See a doctor if it lasts more than a week or keeps coming back.",
            "Go to a hospital at once if you can't swallow or breathe properly.",
        ],
        "links": [_THROAT],
    },
    {
        "asked": r"\b(common cold|a cold|(have|has) (a )?cold|got cold|having cold|cold and|and cold|severe cold|cold (tablets?|medicines?|treatment|symptoms|since|from))\b"
                 r"|\b(runny|running|blocked|stuffy) nose\b|\bnose (is )?(blocked|running)\b|\bsneez\w*|^\W*cold\W*$|\b(for|cure|treat|stop) (the )?cold\b",
        "not_asked": r"\bcold (water|drinks?|weather|sweat|hands|feet)\b",
        "allows_child": True,
        "answer": "A cold gets better by itself. Rest, and drink plenty of fluids.",
        "points": [
            "For fever or aches, you can take paracetamol as the pack says. Many cold tablets already have it, so don't take both.",
            "Gargling warm salt water can ease a sore throat, except for children. Don't give aspirin to anyone under 16.",
            "Antibiotics don't work on a cold.",
            "See a doctor if a fever lasts more than 3 days, the cold isn't better after 10 days, or you have chest pain or trouble breathing.",
        ],
        "links": [_COLD],
    },
    # ---- Pain ----
    {
        "asked": r"\bhead ?aches?\b|\bhead\b.{0,15}\b(pain\w*|ach\w*|hurt\w*)\b|\bpain\b.{0,10}\bhead\b",
        "not_asked": r"\bmigraine|\b(fell|fall|hit|bang\w*|accident|injur\w*)\b",
        "answer": "Rest, drink water, and don't skip meals. For the pain, you can take paracetamol as the pack says.",
        "points": [
            "Take a break from screens, and don't drink alcohol.",
            "See a doctor if headaches keep coming back, get worse, or come with vomiting or changes in your sight.",
            "Go to a hospital at once if it is sudden and extremely painful, follows a head injury, or comes with weakness, confusion, "
            "fits, or a fever and stiff neck.",
        ],
        "links": [_HEADACHE, _TENSION],
    },
    {
        "asked": r"\b(period|menstrual|menstruation)s?\b.*\b(pain\w*|cramps?|hurt\w*)\b|\b(pain\w*|cramps?)\b.*\b(periods?|menstrual|menstruation)\b",
        "answer": "Put a warm water bag wrapped in a cloth on your belly. A warm bath, a gentle walk or a massage can help too.",
        "points": [
            "For the pain, you can take paracetamol or ibuprofen as the pack says. Don't take ibuprofen if you have a fever, "
            "stomach ulcer or kidney disease, or could be pregnant.",
            "See a doctor if the pain stops your daily work, is getting worse, or your periods become heavier or irregular.",
            "Get help the same day if the pain is severe and painkillers don't help.",
        ],
        "links": [(f"Period pain ({_NHS})", "https://www.nhs.uk/symptoms/period-pain/"),
                  (f"Ibuprofen for adults ({_NHS})", "https://www.nhs.uk/medicines/ibuprofen-for-adults/")],
    },
    {
        "asked": r"\bback ?(ache|pain)\b|\bback\b.{0,15}\b(pain\w*|ach\w*|hurt\w*)\b|\bpain\b.{0,15}\bback\b",
        "not_asked": r"\b(fell|fall|accident|injur\w*)\b",
        "answer": "Keep moving and do your normal activities as much as you can. Don't stay in bed for long.",
        "points": [
            "A warm pack can ease stiffness, and an ice pack can ease pain and swelling. Wrap either one in a cloth.",
            "Ask a pharmacist which painkiller is right for you.",
            "See a doctor if it isn't better after a few weeks, or right away if you also have a fever or the pain is severe.",
            "Go to a hospital at once for weakness or numbness in both legs, trouble passing urine or stools, or chest pain.",
        ],
        "links": [(f"Back pain ({_NHS})", "https://www.nhs.uk/conditions/back-pain/")],
    },
    {
        "asked": r"\btooth ?aches?\b|\b(tooth|teeth)\b.*\b(pain\w*|hurt\w*|ach\w*)\b|\bpain\b.*\b(tooth|teeth)\b",
        "answer": "Rinse with warm salt water and eat soft food, but see a dentist. The cause needs treatment.",
        "points": [
            "For the pain, you can take paracetamol as the pack says.",
            "Go to a hospital at once if your face, mouth or neck is swollen and you can't breathe, speak or swallow well.",
        ],
        "links": [(f"Toothache ({_NHS})", "https://www.nhs.uk/symptoms/toothache/")],
    },
    # ---- Stomach ----
    {
        "asked": r"\bloose ?(motions?|stools?)\b|\bmotions\b|\bdiarrhoea\b",
        "not_asked": r"\b(prevent\w*|blood\w*)\b",
        "allows_child": True,
        "answer": "Drink ORS often, and keep eating light food. The biggest danger is losing too much water.",
        "points": [
            "Mix the ORS packet with clean water exactly as it says. Take small sips if you feel sick.",
            "Avoid fruit juice and fizzy drinks. They can make it worse.",
            "Don't give a child under 12 medicine that stops loose motions. Keep breastfeeding a baby, and ask a doctor about zinc.",
            "See a doctor for blood in the stool, very little urine, or if it lasts more than 3 days. For a baby, go the same day.",
            "Go to a hospital at once if the person is confused, very sleepy, or can't keep any fluid down.",
        ],
        "links": [_DIARRHOEA, _STOMACH_BUG, _DRY],
    },
    {
        "asked": r"\b(blood\w*)\b.*\b(stools?|motions?|diarrhoea|poo)\b|\b(stools?|motions?|diarrhoea|poo)\b.*\bblood\w*\b",
        "not_asked": r"\bpiles\b",
        "allows_child": True,
        "answer": "See a doctor today for blood in the stool.",
        "points": ["Go to a hospital at once if there is a lot of blood, the stool is black and sticky, or the person is weak or dizzy.",
                   "If there are loose motions too, keep drinking ORS on the way."],
        "links": [_STOMACH, _STOMACH_BUG],
    },
    {
        "asked": r"\bvomit\w*|\bthrowing up\b|\bnausea\b|\bfeel(ing)? like vomiting\b",
        "not_asked": r"\b(blood|poison\w*|swallowed|tablets? overdose|head)\b",
        "allows_child": True,
        "answer": "Take small sips of ORS or water often, and rest. Eat light food when you can.",
        "points": [
            "Avoid oily and spicy food, fruit juice and fizzy drinks.",
            "See a doctor if it lasts more than 2 days or you pass very little urine. For a baby, go the same day.",
            "Go to a hospital at once if you can't keep any fluid down, the vomit has blood or is green, or there is severe stomach pain, "
            "a severe headache or confusion.",
        ],
        "links": [_STOMACH_BUG, _DRY],
    },
    {
        "asked": r"\b(acidity|heart ?burn|indigestion|gastric|gas (problem|trouble|pain)|gas in|acid reflux|bloat\w*)\b|^\W*(i have |having )?gas\W*$",
        "not_asked": r"\b(cylinder|leak\w*|lpg)\b",
        "answer": "Eat smaller, less oily and less spicy meals, and don't eat in the 3 hours before bed. An antacid from a pharmacist can ease the burning.",
        "points": [
            "Cut down on tea, coffee, cola and alcohol, and don't smoke.",
            "Don't take ibuprofen or aspirin unless a doctor prescribed it. They can make it worse.",
            "See a doctor if it keeps coming back, or you are losing weight or find it hard to swallow.",
            "Call 112 if the pain is in the chest, feels tight, or spreads to the arm, neck or jaw. It could be a heart attack.",
        ],
        "links": [_INDIGESTION, (f"Heart attack ({_NHS})", "https://www.nhs.uk/conditions/heart-attack/")],
    },
    {
        "asked": r"\bconstipat\w*|\b(hard stools?|no motion|motion (is )?not coming|can ?not (poo|pass stools?|pass motion))\b",
        "answer": "Drink plenty of water, eat more fibre such as fruit, vegetables and whole grains, and walk every day.",
        "points": [
            "Go to the toilet at the same time each day, and don't hold it in.",
            "If that doesn't help, ask a pharmacist about a laxative. Use it only for a short time.",
            "See a doctor for blood in the stool, stomach pain, weight loss, or if it isn't getting better.",
        ],
        "links": [(f"Constipation ({_NHS})", "https://www.nhs.uk/conditions/constipation/")],
    },
    {
        "asked": r"\b(stomach|tummy|belly|abdominal)\b.{0,20}\b(pain\w*|ache|aches|aching|hurt\w*|cramps?|upset)\b|\b(pain\w*|cramps?)\b.{0,20}\b(stomach|tummy|belly|abdomen)\b|\bupset stomach\b",
        "answer": "Rest, take small sips of water, and eat light food. Most stomach aches go away in a day or two.",
        "points": [
            "Don't take ibuprofen or aspirin for it. They can hurt the stomach.",
            "See a doctor if the pain doesn't go away or keeps coming back, or the same day if you are pregnant or it is getting much worse.",
            "Go to a hospital at once if it is sudden and severe, or comes with blood in vomit or stools, green vomit, trouble breathing, "
            "or if you can't pass urine or stools.",
        ],
        "links": [_STOMACH, _INDIGESTION],
    },
    {
        "asked": r"\bnose ?-?bleed\w*|\bnose\b.*\b(bleed\w*|blood)\b|\b(bleed\w*|blood)\b.*\bnose\b",
        "allows_child": True,
        "answer": "Sit down, lean forward, and pinch the soft part of the nose for 10 to 15 minutes. Breathe through the mouth.",
        "points": [
            "Go to a hospital if it doesn't stop after 15 minutes, there is a lot of blood, or it started after a hit on the head.",
            "See a doctor if it happens often, the child is under 2, or you take a blood thinner such as warfarin.",
            "With a fever, it can be a warning sign of dengue. See a doctor right away.",
        ],
        "links": [(f"Nosebleed ({_NHS})", "https://www.nhs.uk/conditions/nosebleed/")],
        "sources": [("Dengue care", "Pale, cold extremities")],
        "in_emergency": True,
    },
    # ---- Other everyday problems ----
    {
        "asked": r"\bbody ?(pains?|aches?|aching)\b|\b(pain|aches?|aching) (all over|in (the |my )?(whole |full |entire )?body)\b|\b(flu|influenza)\b",
        "not_asked": r"\b(vaccin\w*|shots?|prevent\w*|swine|bird)\b",
        "answer": "Rest, sleep, and drink plenty of water. For the aches, you can take paracetamol as the pack says.",
        "points": [
            "Check that your other tablets don't have paracetamol too. Many cold and flu tablets do.",
            "If you also have a fever, don't take ibuprofen, Combiflam, diclofenac or aspirin until a doctor rules out dengue.",
            "See a doctor if you aren't better after 7 days, or sooner if you are pregnant, over 65, or have a long-term illness.",
            "Go to a hospital at once for chest pain, trouble breathing, or blood when you cough.",
        ],
        "links": [(f"Flu ({_NHS})", "https://www.nhs.uk/conditions/flu/"), _PARACETAMOL],
        "sources": [("Dengue care", "Do not use other pain relievers")],
    },
    {
        "asked": r"\b(dizz\w*|giddy|giddiness|light ?headed\w*|vertigo|head (is )?(spinning|reeling))\b",
        "answer": "Lie down until it passes, then get up slowly. Drink plenty of water and rest.",
        "points": [
            "Don't drive, climb or use machines while you are dizzy. Avoid coffee, alcohol and smoking.",
            "If you have diabetes, check your sugar. Low sugar can make you dizzy.",
            "See a doctor if it doesn't go away, keeps coming back, or comes with fainting, vomiting, or changes in hearing or sight.",
            "Call 112 for sudden weakness or numbness on one side, a drooping face, trouble speaking, or chest pain.",
        ],
        "links": [(f"Dizziness ({_NHS})", "https://www.nhs.uk/symptoms/dizziness/"), _LOW_SUGAR,
                  (f"Heart attack ({_NHS})", "https://www.nhs.uk/conditions/heart-attack/")],
    },
    {
        "asked": r"\b(weakness|feel(ing)? (very |so )?(weak|tired)|tired(ness)?|fatigued?|no energy|low energy)\b",
        "not_asked": r"\b(arms?|legs?|hands?|face|side|sudden\w*|muscles?)\b",
        "answer": "Sleep at the same time each day for 6 to 9 hours, eat well, and exercise regularly.",
        "points": [
            "Don't have tea or coffee, or use your phone, just before you sleep.",
            "See a doctor if it lasts a few weeks, affects your daily life, or you are also losing weight.",
        ],
        "links": [(f"Tiredness and fatigue ({_NHS})", "https://www.nhs.uk/symptoms/tiredness-and-fatigue/")],
    },
    {
        "asked": r"\b(itch(y|ing|es)?)\b",
        "not_asked": r"\b(eyes?|throat|private|vagina\w*|penis|anus|ears?|swollen|swelling|bite|bitten)\b",
        "answer": "Don't scratch. Hold a cool, damp cloth on the skin, and use a moisturiser without perfume.",
        "points": [
            "Bathe in cool or lukewarm water, and don't stay in it for long.",
            "Wear loose cotton clothes, avoid perfumed soap, and keep your nails short.",
            "See a doctor if it is severe, is all over the body, comes with a new rash or lump, or doesn't get better.",
        ],
        "links": [(f"Itchy skin ({_NHS})", "https://www.nhs.uk/symptoms/itchy-skin/")],
    },
    {
        "asked": r"\b(sugar|glucose)( level| reading)?s?( is| was| at|=|:)? ?[1-6]?\d\b(?! ?(\.|mmol|hours?|years?|days?|times|%))|\b(sugar|glucose)( level)?s?( is| are| has)?( very| too| so)? (low|less|down|dropp\w*)\b|\blow (blood )?(sugar|glucose)\b|\bhypogly\w*",
        "knows_illness": True,
        "allows_child": True,
        "answer": "Take something sugary now, such as a small glass of fruit juice, a sugary soft drink or glucose tablets.",
        "points": [
            "Check the sugar again after 10 to 15 minutes. If it is still below 4 mmol/L (about 70 mg/dL), have something sugary again.",
            "Once it is back up, eat a snack such as biscuits, or your next meal.",
            "If the person is unconscious or can't swallow, don't give any food or drink. Lay them on their side and call 112.",
            "Tell your doctor if this keeps happening.",
        ],
        "links": [_LOW_SUGAR],
        "in_emergency": True,
    },
    {
        "asked": r"\b(sugar|glucose)( level)?s?( is| are| has)?( very| too| so)? (high|more|increas\w*|up)\b|\bhigh (blood )?(sugar|glucose)\b|\bhypergly\w*",
        "knows_illness": True,
        "answer": "Take your diabetes medicine as your doctor told you, and cut down on sugary and starchy food.",
        "points": [
            "Don't skip your medicine or change the dose yourself. If you don't have a diagnosis yet, see a doctor for a test.",
            "Exercise regularly. Ask your doctor what to do if it stays high.",
            "Go to a hospital at once if you also have vomiting, stomach pain, fast breathing, fruity-smelling breath, or feel very sleepy or confused.",
        ],
        "links": [(f"High blood sugar ({_NHS})", "https://www.nhs.uk/conditions/high-blood-sugar-hyperglycaemia/")],
    },
]
_BP = r"\b(blood pressure|bp)\b"
_BP_SOURCES = [("High blood", "persistently above a systolic of 140mm"), ("High blood", "shortness of breath), and hypertensive"),
               ("High blood", "If you work hard and sweat a lot"), ("High blood", "not stop them without asking your doctor")]
_BP_HIGH = {
    "answer": "See a doctor to confirm it. One high reading isn't enough: blood pressure is too high when it stays above 140/90 on repeated checks.",
    "points": [
        "If it is above 180/120, go to a hospital. Call 112 if there is also chest pain, breathlessness, confusion or weakness on one side.",
        "If you already have tablets for it, take them as your doctor told you. Don't stop or change them yourself.",
        "Eat less salt, exercise daily, and don't smoke.",
    ],
    "sources": _BP_SOURCES,
}
_BP_VERY_HIGH = {
    "answer": "That is dangerously high. Go to a hospital now.",
    "points": ["Call 112 if there is also chest pain, breathlessness, confusion or weakness on one side.",
               "Don't take extra tablets on your own."],
    "sources": _BP_SOURCES[:2],
}
_BP_FINE = {
    "answer": "That reading isn't high. Normal blood pressure is about 130/80, and it is too high when it stays above 140/90.",
    "points": ["If you take tablets for it, don't stop them without asking your doctor.",
               "If you feel unwell, see a doctor."],
    "sources": [("High blood", "normal blood pressure is 130 systolic"), _BP_SOURCES[0], _BP_SOURCES[3]],
}
_JAUNDICE = {
    "answer": "Jaundice is a yellow colour in the skin or the whites of the eyes. See a doctor today, because the cause needs to be found.",
    "points": [
        "It can come from hepatitis, gallstones, too much alcohol, or other liver problems.",
        "Dark urine, pale stools and itchy skin can come with it.",
        "Ask your doctor before you take any medicine.",
    ],
    "links": [(f"Jaundice ({_NHS})", "https://www.nhs.uk/conditions/jaundice/")],
    "sources": [("Viral hepatitis", "Dark urine and clay colored stools")],
}
_TB = ("TB questions and answers (health ministry, India)", "https://tbcindia.mohfw.gov.in/faqs/")
for _entry in ANSWERS:
    _entry["links"] = [_TB if link == "TB" else link for link in _entry["links"]]

_PREGNANT = {
    "answer": "In pregnancy, ask your doctor before taking any medicine. Paracetamol is the usual choice for fever or pain, in the dose on the pack.",
    "points": ["Don't take ibuprofen or aspirin unless your doctor told you to.",
               "See a doctor the same day for a fever, stomach pain, bleeding, or a severe headache."],
    "links": [_TENSION, _STOMACH],
    "sources": [("Malaria", "safely given at any age")],
}
# The answers above may not fit these, so the question goes to the other guidelines
_SPECIAL = re.compile(
    r"\b(dengue|malaria|chikungunya|zika|typhoid|jaundice|hepatitis|cancer|hiv|aids|chemo\w*|dialysis|transplant|surgery|operation"
    r"|heart (attack|pain|failure)|covid|snake\w*|dog|cat|monkey|(?<!heart )burn(t|s|ed)?|overdos\w*|poison\w*)\b"
    r"|\b(can|does|do|will)\b.*\bcause\b", re.I)
_ILLNESS = re.compile(r"\b(diabet\w*|asthma|kidneys?|liver|ulcers?|heart (disease|problem|patient|condition))\b", re.I)
_PREGNANCY = re.compile(r"\b(pregnan\w*|expecting a baby)\b", re.I)


def chat(question: str) -> Optional[str]:
    """The reply to a greeting, thanks or "what can you do?", or None."""
    said = re.sub(r"[^a-z0-9]+", " ", question.lower().replace("'", " ")).strip()
    return next((reply for asked, reply in _CHAT if re.fullmatch(asked, said)), None)


def _blood_pressure(question: str) -> Optional[Dict[str, Any]]:
    """An answer to "my bp is 150/100" or "bp high what to do", or None."""
    if not re.search(_BP, question, re.I) or re.search(_CHILD, question, re.I) or _PREGNANCY.search(question):
        return None
    reading = re.search(r"\b(\d{2,3})\s*(?:/|over|by)\s*(\d{2,3})\b", question)
    if reading:
        upper, lower = int(reading[1]), int(reading[2])
        if not (90 <= upper <= 300 and 60 <= lower <= 200):  # low, or not a real reading
            return None
        if upper >= 180 or lower >= 120:
            return _BP_VERY_HIGH
        return _BP_HIGH if upper > 140 or lower > 90 else _BP_FINE
    alone = re.search(r"\b(?:bp|pressure)(?: is| was| reading| level| at|=|:)* ?(\d{3})\b(?! ?(?:mg|ml))", question, re.I)
    if alone and 100 <= int(alone[1]) <= 300:
        upper = int(alone[1])
        return _BP_VERY_HIGH if upper >= 180 else _BP_HIGH if upper > 140 else _BP_FINE
    if re.search(r"\b(bp|pressure)( is| has| reading| level)*( very| too| so)? (high|increas\w*|up|raised)\b|\b(have|has|having|got|for|with) high (bp|blood pressure)\b",
                 question, re.I) and re.search(r"\bwhat (to|should|can|must) (i |we |be )?do(ne)?\b|^\W*((i|my|he|she|father|mother|have|has|having|got|high|very|too|is|blood|pressure|bp)\W*)+$", question, re.I):
        return _BP_HIGH
    return None


def find(question: str) -> Optional[Dict[str, Any]]:
    """The fixed answer to an everyday problem, or None."""
    if re.search(r"\bjaundice\b|\byellow (eyes?|skin)\b|\b(eyes?|skin) (is |are |turn\w* )?yellow\b", question, re.I) and not re.search(
            rf"{_CHILD}|\b(eat|food|diet|drink|milk|cure\w*|prevent\w*|spread\w*|vaccin\w*|juice)\b", question, re.I):
        return _JAUNDICE
    if _SPECIAL.search(question):
        return None
    pressure = _blood_pressure(question)
    if pressure:
        return pressure
    for entry in ANSWERS:
        if not re.search(entry["asked"], question, re.I) or re.search(entry.get("not_asked", r"(?!)"), question, re.I):
            continue
        if _PREGNANCY.search(question):
            return _PREGNANT
        if re.search(_CHILD, question, re.I) and not entry.get("allows_child"):
            continue
        if _ILLNESS.search(question) and not entry.get("knows_illness"):
            first = "Because of your other illness, ask your doctor before you take any tablet."
            return {**entry, "points": [first, *entry["points"]]}
        return entry
    return None
