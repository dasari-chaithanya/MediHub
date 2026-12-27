"""
Asks the assistant a fixed list of questions and saves the answers in assistant_check.txt, so
they can be read against the guidelines. Needs Ollama. Doesn't touch ayuva.db.
    python tools\check_assistant.py
"""
import logging
import os
import sys
import time

import httpx

import use_backend  # noqa: F401  (must come first)

from assistant.answer import MODEL, OLLAMA_URL, answer_in_pieces, load_model, model_name, setup_problem

COVERED = [
    "What should I do right after a dog bites me?", "My cat scratched me, what do I do?",
    "How do I treat a burn at home?", "Can I put toothpaste on a burn?",
    "What are the warning signs of dengue?", "Can I take ibuprofen for dengue?", "How much water to drink in dengue?",
    "Should we tie a tight rope above a snake bite?", "What should I not do after a snake bite?",
    "What blood pressure is too high?", "How can I lower my blood pressure without tablets?",
    "How do I stop heavy bleeding from a cut?", "What should I do if someone is choking?",
    "My father has a seizure, what do I do?", "What to do for an electric shock?",
    "How does hepatitis B spread?", "Can hepatitis B mother breastfeed?",
    "Is malaria treated with chloroquine?",
    "i have fever what tablet to take ?", "hedache", "loose motions", "gas problem", "Do antibiotics work for a common cold?",
]
NOT_COVERED = [
    "Can I drink milk with jaundice?", "How is thyroid treated?", "What is the best diet for diabetes?",
    "What are the symptoms of cancer?", "How to treat a migraine?", "Is the covid vaccine safe?",
    "How do I treat kidney stones?", "Can I eat papaya leaves to cure dengue?", "How do I fix a bike tyre?",
]


def on_graphics_card() -> str:
    """How much of the loaded model is on the graphics card. The rest runs on the slower processor."""
    for model in httpx.get(f"{OLLAMA_URL}/api/ps", timeout=10).json().get("models", []):
        if model["name"].startswith(model_name()):
            return f"{model['size'] / 1e9:.1f} GB, {100 * model.get('size_vram', 0) / model['size']:.0f}% on the graphics card"
    return "not loaded"


def main() -> None:
    problem = setup_problem()
    if problem:
        sys.exit(f"{problem}\nDownload Ollama from https://ollama.com/download")
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assistant_check.txt")
    with open(path, "w", encoding="utf-8") as f:
        load_model()
        f.write(f"Model: {MODEL} as {model_name()}, {on_graphics_card()}\n")
        log = logging.StreamHandler(f)  # adds the speed of each answer
        log.setFormatter(logging.Formatter("  (%(message)s)"))
        logging.getLogger("ayuva").addHandler(log)
        logging.getLogger("ayuva").setLevel(logging.INFO)
        for group, questions in (("SHOULD ANSWER", COVERED), ("SHOULD REFUSE", NOT_COVERED)):
            for question in questions:
                start = time.time()
                shown = None
                f.write("\n")
                for reply in answer_in_pieces(question):
                    if shown is None and (reply["answer"] or reply["first_steps"] or reply["points"]):
                        shown = time.time() - start
                line = f"[{group}] {question} -> {reply['kind']}, {time.time() - start:.0f} s"
                if shown is not None:
                    line += f", first words after {shown:.0f} s"
                print(line)
                f.write(f"{line}\n")
                if reply["message"]:
                    f.write(f"  {reply['message']}\n")
                if reply["answer"]:
                    f.write(f"  {reply['answer']}\n")
                for step in (reply["first_steps"] or {"points": []})["points"]:
                    f.write(f"  * {step['text']}\n")
                for point in reply["points"]:
                    f.write(f"  - {point['text']} {point['sources'] or ''}\n")
                for source in reply["sources"]:
                    f.write(f"      [{source['number']}] {source['title']}, page {source['pages']}: {source['excerpt']}\n")
                f.flush()
    print(f"Saved in {path}")


if __name__ == "__main__":
    main()
