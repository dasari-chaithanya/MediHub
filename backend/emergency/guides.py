"""
First-aid guides for the emergency page. Fixed text, no AI.

Some are the assistant's own first-aid steps, which come mostly from the stored guidelines. The rest
are reworded in simple English from the pages in "sources", read on 27 December 2026. "999" on the
British pages is 112 in India.

No doctor has reviewed them yet.
"""
from functools import lru_cache
from typing import Any, Dict, List

from assistant import first_aid, guidelines

_NHS = "NHS, United Kingdom"

# "signs" say when the guide applies
_GUIDES: List[Dict[str, Any]] = [
    {
        "topic": "cpr",
        "title": "Not responding and not breathing (CPR)",
        "signs": "An adult who doesn't answer or move when you tap their shoulders and shout, and isn't breathing normally.",
        "steps": [
            "Make sure the place is safe for you.",
            "Tap their shoulders and speak loudly. If they don't respond, call 112 or 108, or make someone else call. Put the phone on speaker.",
            "If they aren't breathing normally, lay them on their back on a hard surface.",
            "Put the heel of one hand on the centre of the chest, and the other hand on top.",
            "Push down hard, 5 to 6 cm, and let the chest come back up each time.",
            "Push fast: 120 times a minute, which is 2 pushes every second.",
            "Don't stop until they move, cough or speak, or until help takes over. If someone else is there, take turns.",
        ],
        "sources": [{"title": "Compression-only life support for the public (Indian Journal of Anaesthesia 2017)",
                     "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC5702999/"}],
    },
    {
        "topic": "heart_attack",
        "title": "Heart attack",
        "signs": "Chest pain that feels like squeezing or crushing and may spread to the arm, neck or jaw, with sweating, "
                 "short breath or feeling sick.",
        "steps": [
            "Call 112 or 108. Don't let them drive.",
            "Make them sit and rest on the floor, with knees bent and the back supported. A chair is also fine.",
            "Give 300 mg of aspirin if there is some. Never give it to someone who is allergic to aspirin.",
            "If they have a GTN spray for angina, they should use it.",
            "Keep checking that they respond and breathe. If they stop, start CPR.",
        ],
        "sources": [{"title": f"Heart attack ({_NHS})", "url": "https://www.nhs.uk/conditions/heart-attack/"}],
    },
    {
        "topic": "stroke",
        "title": "Stroke",
        "signs": "One side of the face drops, one arm is weak or numb, or the speech is slurred or confused. One of these is enough.",
        "steps": [
            "Call 112 or 108 at once and say that you think it is a stroke.",
            "Give nothing to eat or drink, because swallowing may be hard for them.",
            "Keep them comfortable, and keep checking that they respond.",
            "Go to a hospital even if the signs go away.",
        ],
        "sources": [{"title": f"Symptoms of a stroke ({_NHS})", "url": "https://www.nhs.uk/conditions/stroke/symptoms/"},
                    {"title": "Stroke (St John Ambulance, United Kingdom)", "url": "https://www.sja.org.uk/first-aid-advice/stroke/"}],
    },
    {
        "topic": "severe_allergy",
        "title": "Severe allergic reaction",
        "signs": "Swelling of the throat or tongue, hard or noisy breathing, or feeling faint, often soon after a food, medicine or sting.",
        "steps": [
            "If they have an adrenaline injector, such as an EpiPen, use it now.",
            "Call 112 or 108 and say that it is a severe allergic reaction.",
            "Make them lie down, with the legs raised if they like. If breathing is hard, raise the shoulders or let them sit up "
            "slowly. A pregnant woman should lie on her left side.",
            "Don't let them stand or walk, even if they feel better.",
            "If an insect stung them and the sting is still in the skin, try to remove it.",
            "If they aren't better after 5 minutes, use a second injector if there is one.",
        ],
        "sources": [{"title": f"Anaphylaxis ({_NHS})", "url": "https://www.nhs.uk/conditions/anaphylaxis/"}],
    },
    {
        "topic": "poisoning",
        "title": "Poison, or too much medicine",
        "signs": "Someone swallowed a poison, a chemical or too many tablets, even if they feel fine.",
        "steps": [
            "Call 112 or 108 if they faint, can't breathe well or have fits. Otherwise have someone take them to a hospital now.",
            "Don't make them vomit.",
            "Don't give them anything to eat or drink.",
            "If they are unconscious but breathing, lay them on their side. If they aren't breathing, start CPR.",
            "Take the bottle, packet or strip to show the doctors.",
            "For advice, call the National Poisons Information Centre at AIIMS, open day and night: 1800 116 117.",
        ],
        "phone": {"name": "Poisons Information Centre", "number": "1800116117"},
        "sources": [{"title": f"Poisoning ({_NHS})", "url": "https://www.nhs.uk/conditions/poisoning/"},
                    {"title": "List of poison information centres (NCDC, India)",
                     "url": "https://ncdc.mohfw.gov.in/wp-content/uploads/2025/07/List-of-Poison-Information-Information-Centres.pdf"}],
    },
    {
        "topic": "heat_stroke",
        "title": "Heat stroke",
        "signs": "After heat: confusion, fainting or fits, a very hot body, or hot skin without sweat.",
        "steps": [
            "Call 112 or 108.",
            "Move them to a cool place.",
            "Cool them right away in any way you can: wet towels or sheets, or ice packs on the neck, armpits and groin.",
            "Keep the head and shoulders slightly raised.",
            "Don't give aspirin or paracetamol for this.",
        ],
        "sources": [{"title": "Heat-related illnesses, training manual for community members (NCDC, India)",
                     "url": "https://ncdc.mohfw.gov.in/wp-content/uploads/2024/05/"
                            "2-Training-Manual-for-Community-Members-Recognising-and-Preventing-Heat-Related-Illnesses.pdf"}],
    },
]


def _from_assistant(entry: Dict[str, Any]) -> Dict[str, Any]:
    pages: Dict[tuple, Dict[str, Any]] = {}
    for passage in guidelines.first_aid_passages(entry["sources"]):
        start, url = passage["page_start"], passage.get("url")
        if url and "/publications/" not in url:
            url = f"{url}#page={start}"
        pages.setdefault((passage["title"], start), {"title": f"{passage['title']}, page {start}", "url": url})
    return {
        "topic": entry["topic"],
        "title": entry["title"].removesuffix(": do this first"),
        "signs": None,
        "steps": [text for text, _ in entry["steps"]],
        "phone": None,
        "sources": list(pages.values()) + [{"title": title, "url": url} for title, url in entry.get("links", [])],
    }


@lru_cache(maxsize=1)
def all_guides() -> List[Dict[str, Any]]:
    return [{"phone": None, **guide} for guide in _GUIDES] + [_from_assistant(entry) for entry in first_aid.STEPS]
