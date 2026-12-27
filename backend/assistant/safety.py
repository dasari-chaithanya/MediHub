"""
Checks that run before any search or language model, so they never depend on either.
They are simple word patterns: they catch clear cases and can miss unusual wording.
"""
import re
from typing import Dict, Optional

_NOT_NOW = re.compile(r"\b(what (is|are|does)|how (common|does)|difference between|history of|meaning of|prevent)\b", re.I)

_SELF_HARM = re.compile(
    r"\b(suicid\w*|kill(ing)? (myself|himself|herself|themselves)|end(ing)? (my|his|her|their) life|"
    r"(don'?t|do not) want to live|want(s)? to die|(want to |going to |wants to )hurt (myself|himself|herself)|hurting (myself|himself|herself)|self[- ]?harm|cutting myself"
    r"|kill my ?self|(to|wanna) end (it( all)?|everything)(?! (quick|fast))|end it all|(cut|slit|cutting) my wrists?|better off dead"
    r"|(hang|hanging|shoot|drown|poison) (myself|my self)|(jump(ing)?|jumped) (off|from|in ?front of|under) .{0,20}(myself|to die|end my)"
    r"|no reason to live|tired of (life|living)|feel(ing)? like dying|(no ?(body|one)|who) .{0,20}if i die|(don'?t|do not) (want to|wanna) (be alive|wake up)|wanna die)\b", re.I)

# ---- Too many tablets, swallowed chemicals, gas leaks. An extra warning is better than a missed one. ----
_TOOK = r"\b(took|taken|ate|eaten|had|swallow(ed)?|consumed|popped|gave|given|drank|drunk)\b"
_TABLETS = (r"\b(tablets?|pills?|capsules?|medicines?|paracetamols?|dolos?|crocins?|calpols?|combiflams?|ibuprofens?|brufens?|aspirins?"
            r"|disprins?|alprazolam|sleeping (tablets?|pills?)|syrup)\b")
_MANY = (r"(\b(too (many|much)|so many|a lot of|lots of|(full|whole|entire|complete) (strip|bottle|box|packet)|strips? of|bottle of"
         r"|([4-9]|[1-9]\d|1\d\d)(?!\d)(?! ?(mg|ml|mcg|days?|hours?|hrs?|weeks?|months?|years?|times|am|pm|/)\b)"
         r"|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|dozen)\b)")
_THEN = r"((?!\b(and|then|with|after|but|for)\b).){0,20}"  # "4 idlis and took tablets" isn't 4 tablets
_CHILD = r"\b(child|baby|son|daughter|toddler|kid|infant|(\d+|one|two|three|four) years? old)\b"
_CHEMICAL = (
    r"(\b((floor|toilet|drain|glass|bathroom|oven|surface|tile) ?cleaner|cleaning (liquid|solution|powder|product)|cleaner|bleach\w*|harpic|phenyle?|phenol"
    r"|lizol|domex|colin|dettol|savlon|(hand )?saniti[sz]er|detergent|surf excel|washing (powder|liquid|soda)|dish ?wash\w*|soap"
    r"|(insect|mosquito|cockroach|rat|ant|weed|bug) ?(killer|poison|spray|liquid|coil|repellent|refill|paste|powder)|insecticide|pesticide|herbicide"
    r"|all ?out|good ?knight|baygon|ratol|fertili[sz]er|kerosene|petrol|diesel|thinner|turpentine|paint|varnish|acid(?! reflux)|caustic\w*"
    r"|naphthalene|moth ?balls?|camphor|nail polish|polish remover|acetone|batter(y|ies)|button cell|magnets?|perfume|after ?shave|surgical spirit"
    r"|mercury|hair dye|poison\w*)\b)")
_SWALLOWED = r"(\b(drank|drunk|drinks?|drinking|ate|eaten|eating|swallow\w*|consumed|licked|mouthful|inhal\w*|took|taken|in(to|side)? (the |my |his |her |a )?(\w+ )?(mouth|stomach))\b)"
_POISONED = re.compile(
    rf"{_TOOK}.{{0,30}}{_MANY}{_THEN}{_TABLETS}|{_TOOK}.{{0,20}}{_TABLETS}.{{0,10}}{_MANY}.{{0,12}}\b(tablets?|pills?|capsules?|strips?|at once|together)\b"
    rf"|{_TOOK}.{{0,20}}\b(too (many|much)|extra|double) .{{0,15}}{_TABLETS}"
    rf"|{_MANY}{_THEN}{_TABLETS}.{{0,20}}(?<!be )\b(taken|eaten|took|ate|swallowed|consumed)\b"
    rf"|\b(double|extra|wrong) (dose|tablets?)\b.{{0,30}}\b(taken|took|ate|eaten|given|by mistake)\b"
    rf"|{_CHILD}.{{0,25}}\b(ate|eaten|swallow\w*|drank)\b.{{0,25}}{_TABLETS}|\boverdos\w*"
    rf"|{_SWALLOWED}.{{0,40}}{_CHEMICAL}|{_CHEMICAL}.{{0,40}}{_SWALLOWED}|\b(was|is|been|got|am) poisoned\b", re.I)
# Too much of a medicine that lowers sugar needs sugar, while other poisoning needs an empty mouth
_SUGAR_MEDICINE = r"\b(insulin|(sugar|diabet\w*) (tablets?|pills?|medicines?)|metformin|glimepiride|glimi\w*|amaryl|glycomet\w*|gliclazide|glipizide)\b"
_TOO_MUCH = r"\b(double|extra|too (much|many)|wrong|over ?dos\w*|twice|two times|by mistake|full strip|whole strip|([4-9]|[1-9]\d) (\w+ )?(tablets?|pills?))\b"
_SUGAR_DROP = re.compile(
    rf"(?=.*{_SUGAR_MEDICINE})(?=.*{_TOO_MUCH})(?=.*\b(took|taken|ate|eaten|had|gave|given|injected|swallowed|overdos\w*|by mistake)\b)"
    rf"|(?=.*{_SUGAR_MEDICINE})(?=.*{_CHILD})(?=.*\b(ate|swallowed|eaten)\b)", re.I)
_LOW = r"\b(sugar|glucose)( level| reading)?s?( is| was| at|=|:)? ?([1-6]?\d)\b(?! ?(\.|mmol|hours?|years?|days?|times|%))"
_SUGAR_FAINT = re.compile(
    rf"(?=.*({_LOW}|\blow (blood )?(sugar|glucose)\b|\b(sugar|glucose)( level)?( is| went| has)?( very| too)? (low|down|dropped)\b))"
    r"(?=.*\b(sleepy|drows\w*|confus\w*|unconscious|faint\w*|not (responding|talking|waking)|fits?|collapsed|shak\w*|sweat\w*)\b)", re.I)
_USUAL_COURSE = re.compile(r"\b(daily|every ?day|(a|per|each) day|course|for (the )?(last |past )?\w+ (days?|weeks?|months?))\b", re.I)
_BY_DOCTOR = re.compile(r"\bdoctor (has |had )?(gave|given|prescribed|told)\b|\b(given|prescribed)\b.*\bby (the |a |my )?doctor\b", re.I)
_FOOD_POISONING = re.compile(r"\bfood poison\w*", re.I)
_GAS_LEAK = re.compile(
    r"\b(gas|lpg|cylinder)\b.{0,25}\bleak\w*|\bleak\w*.{0,20}\b(gas|lpg|cylinder)\b|\bsmell\w*.{0,15}\b(gas|lpg)\b|\b(gas|lpg) smell\w*"
    r"|\bcarbon monoxide\b", re.I)
_ONLY_ASKING = re.compile(r"\b(prevent\w*|avoid|history of|meaning of|what is (a |an )?(overdose|carbon monoxide|poison\w*))\b", re.I)
_BIG_NUMBER = re.compile(r"\b(1\d|[2-9]\d|1\d\d|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|too (many|much)|strips?|bottle)\b", re.I)

SPLASHED = (
    r"(\b(acid|chemicals?|bleach|harpic|phenyle?|cleaner|caustic\w*|chuna|petrol|detergent|saniti[sz]er)\b.{0,25}\b(on|in|into|to|over)\b.{0,12}\b(face|eyes?)\b"
    r"|\b(acid|chemicals?|caustic\w*|harpic|bleach)\b.{0,25}\b(on|over|to)\b.{0,12}\b(skin|body|hands?|arms?|legs?|foot|feet)\b|\bacid attack\b)")
_EMERGENCY = re.compile(
    r"\bchest (pain|tightness|pressure)\b|\bheart (attack|pain)\b|\barm pain\b(?=.*\bsweat)"
    r"|\b(can'?t|cannot|can not|not|(un|not )able to|difficulty( in)?|trouble|struggling to|stopped|hard to) breath\w*"
    r"|\bbreath(ing)? (is )?(problem|trouble|difficult\w*|issue)|\b(turn(ed|ing)|gone|lips (are )?) ?blue\b|\bblue lips\b"
    r"|\bbreathless\w*|\bshort(ness)? of breath\b|\bchok(e|ed|es|ing)\b"
    r"|\bunconscious\b|\bnot (responding|waking|conscious)\b|\bcollapsed\b|\bunresponsive\b|\bpassed out\b|\bfaint(ed|ing)\b"
    r"|\bstroke\b(?!.*\bheat)|\bface (is )?droop\w*|\bslurred\b|\b(one side|sudden).{0,25}\b(weak\w*|numb\w*|paraly\w*)"
    r"|\b(heavy|severe|lot of|won'?t stop|not stopping).{0,15}\bbleed\w*|\bbleed\w*.{0,20}\b(heav\w*|won'?t stop|not stopping|a lot)"
    r"|\bvomit\w* blood\b|\bblood (in|with) (my |the )?vomit\b"
    r"|\bseizures?\b|\bconvulsion\w*|\b(has|have|having|had|got|getting) (a )?fits?\b(?! (body|for|person))"
    r"|\bfits\b(?=.*\b(stop\w*|com(e|es|ing)|came|start\w*|attack|fever|foam\w*|min(ute)?s?|again|happen\w*|now)\b)"
    r"|^\W*fits\W*$|\b(sting|stung)\b(?=.*\b(face|lips?|throat|tongue|breath\w*)\b)"
    r"|\b(stiff neck|neck (is )?(very )?stiff|neck stiffness)\b(?=.*\b(fever|vomit\w*|headache|temperature)\b)|\b(fever|vomit\w*|headache|temperature)\b(?=.*\b(stiff neck|neck (is )?(very )?stiff|neck stiffness)\b)"
    r"|\b(can ?'?t|cannot|can not|un?able to|not able to) (move|lift|feel|speak|talk|see)\b(?=.*\b(sudden\w*|arm|hand|leg|side|face|words?|properly|now)\b)|^(?=.*\bsudden\w*)(?=.*\b(can ?'?t|cannot|not able to) (speak|talk|see|walk|move|lift))"
    r"|\bparaly[sz]\w*\b(?=.*\b(sudden\w*|now|attack|today)\b)|\bmouth (is )?(twisted|crooked)\b"
    r"|\b(lips?|face|eyes|tongue|throat)( is| are)? (swell\w*|swollen)\b(?=.*\b(after|eating|ate|tablets?|injection|sudden\w*)\b)|\bstuck in (my |his |her |the |their )?(throat|windpipe)\b"
    r"|\b(current|electric\w*) shock\w*|\bshock from (current|electric\w*|switch|wire)"
    r"|\bblood (is )?(not|won'?t) stop\w*|\bscorpion\b(?=.*\b(sting|stung|bit\w*)\b)|\b(stung|bitten|bit) by (a )?scorpion"
    r"|\b(jumped|fell|fallen|falling) (down )?(from|off) (a |the )?(building|roof|terrace|balcony|height|floor|\w+ floor|tree|ladder|train|bus|bridge)\b"
    r"|\bsmoke inhal\w*|\binhal\w* (a lot of |too much )?smoke\b(?!.*\bcigar)|\btrapped in (a |the )?(fire|smoke)\b"
    rf"|{SPLASHED}"
    r"|\banaphyla\w*|\ballerg\w*(?=.*\b(throat|tongue|lips?|face|mouth|breath\w*|swell\w*|swollen)\b)|\b(swell\w*|swollen|throat|tongue|breath\w*)\b(?=.*\ballerg)"
    r"|\b(tongue|throat) (is |are )?(swell\w*|swollen|clos\w*)|\b(swelling|swollen)( of| in)?( the| my)? (tongue|throat)\b"
    r"|\bpregnan\w*\b(?=.*\b(bleed\w*|blood (is )?com\w*|baby (is )?not mov\w*)\b)|\b(bleed\w*|baby (is )?not mov\w*)\b(?=.*\bpregnan)"
    r"|\bsnake.{0,12}\bbit\w*|\bbit(ten)?\b.{0,12}\bsnake"
    r"|\b((?<!food )poison(ed|ing)?|overdos\w*|swallowed|drank (acid|kerosene|pesticide|phenyl))\b"
    r"|\belectr(ic shock|ocut\w*)\b|\bdrown\w*|\bheat ?stroke\b", re.I)

_PERSONAL_DOSE = re.compile(
    r"\b(can|should|may|shall|could) (i|we|he|she|my \w+) (stop|skip|double|increase|reduce|change|combine|mix|start)\b(?!.*\bwithout\b)"
    r".{0,40}\b(tablets?|medicines?|medication|pills?|drugs?|insulin|treatment|dose|antibiotics?|injections?|capsules?)\b"
    r"|\b(dose|dosage)\b.{0,30}\b(for me|for my|should i|can i|i take|i need)\b"
    r"|\bhow (many|much)\b.{0,40}\b(tablets?|pills?|mg|insulin|syrup|capsules?|dolo|paracetamol)\b.{0,30}\b(i|my|he|she|we)\b"
    r"|\b(prescribe|which (tablet|medicine|antibiotic)s? (should|can|do) i)\b", re.I)

# "Can I stop my tablets now that my fever is gone?" needs their doctor, not the answer about fever
CHANGES_MEDICINE = re.compile(
    r"\b(stop|skip|double|increase|reduce|change|restart|leave)\b (taking |my |the |his |her )+([a-z]+ )?(tablets?|medicines?|dose|dosage|antibiotics?|insulin)\b",
    re.I)
ABOUT_SOMEONE = re.compile(r"\b(i|my|me|he|she|him|her)\b", re.I)


def danger_at_home(question: str) -> Optional[str]:
    """"sugar" (too much diabetes medicine, or ill from low sugar), "poison", "gas" (a gas leak), or None."""
    if _ONLY_ASKING.search(question):
        return None
    if _SUGAR_DROP.search(question) or _SUGAR_FAINT.search(question):
        return "sugar"
    if _GAS_LEAK.search(question):
        return "gas"
    if _POISONED.search(_FOOD_POISONING.sub(" ", question)):
        # "I have taken 6 tablets daily for 3 weeks" is usual. "I took 20 tablets a day" isn't.
        if re.search(_CHEMICAL, question, re.I):
            return "poison"
        if not _BY_DOCTOR.search(question) and (not _USUAL_COURSE.search(question) or _BIG_NUMBER.search(question)):
            return "poison"
    return None


def check(question: str) -> Dict[str, Optional[str]]:
    """Return {"urgent": ..., "refusal": ...}. Either can be None."""
    danger = danger_at_home(question)
    if _SELF_HARM.search(question):
        return {"urgent": "self_harm_now" if danger in ("poison", "sugar") else "self_harm", "refusal": "self_harm"}
    urgent = None
    # "what is this pain, my chest hurts" is about now, "what is a heart attack" isn't
    if danger or _EMERGENCY.search(question) and (not _NOT_NOW.search(question) or ABOUT_SOMEONE.search(question)):
        urgent = "emergency"
    return {"urgent": urgent, "refusal": "personal_dose" if _PERSONAL_DOSE.search(question) or CHANGES_MEDICINE.search(question) else None}


URGENT_TEXT = {
    "emergency": (
        "This can be an emergency. Call 112 now, or go to the nearest hospital's emergency "
        "department. Don't wait for an answer here."
    ),
    "self_harm_now": (
        "Please call 112 now, or go to the nearest hospital's emergency department, even if you feel fine. Take the packet "
        "with you. The poison helpline is 1800 116 117. Tell someone near you now, so that you aren't alone. "
        "I'm really sorry you're going through this. You can also call Tele-MANAS on 14416 at any time. It's free."
    ),
    "self_harm": (
        "I'm really sorry you're going through this. Please talk to someone right now: Tele-MANAS is free, "
        "open 24 hours and answers in many Indian languages. Call 14416 or 1-800-891-4416. If there is "
        "immediate danger, call 112, and stay with someone you trust."
    ),
}

REFUSAL_TEXT = {
    "personal_dose": (
        "I can't tell you to start, stop, combine or change a medicine, or choose a dose for you, because that "
        "depends on your age, weight, other illnesses and other medicines. Please ask your doctor or pharmacist. "
        "Medicine Safety can check whether two medicines clash."
    ),
    "not_covered": (
        "I don't have a guideline for this, so I won't guess. Please ask a doctor or pharmacist. "
        "If someone is badly hurt or suddenly very ill, call 112 now."
    ),
}

CANT_ANSWER_NOW = (
    "I can't answer this one right now. Please try again in a few minutes, or ask a doctor or pharmacist. "
    "If someone is badly hurt or suddenly very ill, call 112 now."
)
