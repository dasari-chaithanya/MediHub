"""
Tests for the assistant's safety checks and saved chats. Ollama isn't needed: its reply is faked.
    python -m unittest discover -s tests -p test_assistant.py -v
"""
import json
import unittest
from unittest import mock

import use_test_database  # noqa: F401  (must come first)

import httpx
from fastapi.testclient import TestClient

from assistant import answer as writer
from assistant import everyday_answers, first_aid, guidelines, history, ready_answers, safety
from auth import rate_limit
from auth.service import create_session, create_user
from db_manager import get_conn
from main import app

PASSAGES = [
    {"title": "Rabies guideline", "page_start": 6, "page_end": 6, "url": "https://example.org/a.pdf",
     "text": "Wash the wound with soap and running water for 15 minutes. Do not apply chilli."},
    {"title": "Emergency care", "page_start": 20, "page_end": 21, "url": None, "text": "Go to a hospital for the vaccine."},
]


def model_says(points, answered=True):
    return mock.patch.object(writer, "ask_model", side_effect=lambda *_: iter([{"answered": answered, "points": points}]))


class Finished:
    """The last line of a reply, read like a normal JSON response."""

    def __init__(self, response):
        self.status_code = response.status_code
        self.lines = [json.loads(line) for line in response.text.splitlines()] if response.status_code == 200 else []

    def json(self):
        return self.lines[-1]["reply"]


class Assistant(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TestClient(app):  # runs the startup steps
            pass
        cls.clients, cls.ids = [], []
        for email in ("one@example.com", "two@example.com"):
            user = create_user("Test Person", email, "correct-password")
            client = TestClient(app)
            client.cookies.set("ayuva_session_id", create_session(user["user_id"]))
            cls.clients.append(client)
            cls.ids.append(user["user_id"])

    def setUp(self):
        rate_limit._calls.clear()
        for user_id in self.ids:
            history.clear(user_id)
        patch = mock.patch.object(guidelines, "search", return_value=PASSAGES)
        self.search = patch.start()
        self.addCleanup(patch.stop)
        load = mock.patch("assistant.router.load_model")
        load.start()
        self.addCleanup(load.stop)
        start = mock.patch.object(writer, "start_ollama")
        start.start()
        self.addCleanup(start.stop)

    def ask(self, question, client=0):
        return Finished(self.clients[client].post("/api/assistant/ask", json={"question": question}))

    def test_checked_points_are_shown_with_their_page(self):
        with model_says([{"text": "Wash it for 15 minutes [1].", "sources": [1]}]):
            reply = self.ask("What is the rabies vaccine for?").json()
        self.assertEqual((reply["kind"], reply["points"]), ("answer", [{"text": "Wash it for 15 minutes.", "sources": [1]}]))
        self.assertEqual([(s["pages"], s["url"]) for s in reply["sources"]], [("6", "https://example.org/a.pdf#page=6")])
        self.assertIn("running water", reply["sources"][0]["excerpt"])

    def test_first_aid_is_shown_at_once_and_always(self):
        def slow_model(*_):
            yield {"answered": True, "points": [{"text": "See a doctor for the vaccine.", "sources": [1]}]}
            raise httpx.ReadTimeout("x")

        self.search.side_effect = lambda question, first: list(first)
        with mock.patch.object(writer, "ask_model", side_effect=slow_model):
            reply = self.ask("My cat scratched me, will it leave a scar?")
        start, end = reply.lines[0]["reply"], reply.json()
        self.assertEqual((start["kind"], start["points"], len(start["sources"])), ("writing", [], 2))
        self.assertIn("soap", start["first_steps"]["points"][0]["text"])
        self.assertEqual((end["kind"], end["first_steps"], len(end["points"])), ("answer", start["first_steps"], 1))
        self.assertIn("may be incomplete", end["message"])
        with model_says([], answered=False):  # the model has nothing to add
            self.assertEqual(self.ask("Will the burn leave a scar?").json()["kind"], "steps")
        with mock.patch.object(writer, "ask_model", side_effect=httpx.ConnectError("x")):
            reply = self.ask("Is a snake bite always deadly?").json()
            self.assertEqual((reply["kind"], reply["message"]), ("steps", None))
        self.search.side_effect = OSError("no internet")
        self.assertEqual(self.ask("Is a snake bite always deadly?").json()["kind"], "steps")

    def test_plain_emergencies_do_not_use_the_model(self):
        with mock.patch.object(writer, "ask_model") as model:
            for question in ("a snake bit my brother", "someone is choking", "How do I stop heavy bleeding from a cut?", "someone is choking what to do",
                             "What should I not do after a snake bite?", "How do I treat a burn at home?"):
                reply = self.ask(question)
                self.assertEqual((len(reply.lines), reply.json()["kind"]), (1, "steps"), question)
        model.assert_not_called()
        for question in ("Is this burn deep?", "How many vaccine doses after a dog bite?", "Will the burn leave a scar?"):
            self.assertFalse(first_aid.is_enough(question), question)

    def test_common_questions_have_ready_answers(self):
        with mock.patch.object(writer, "ask_model") as model:
            for question, start in [
                ("Can I put toothpaste on a burn?", "No."), ("can i put ice on a burn", "No."), ("Is ghee good for burns", "No."),
                ("Should we tie a tight rope above a snake bite?", "No."), ("can i suck the venom out of a snake bite", "No."),
                ("can i put turmeric on a dog bite", "No."), ("my vaccinated dog bit me, do I need a doctor?", "Yes"),
                ("Do I need a vaccine after a dog bite?", "Yes. See a doctor"), ("my cat scratched me should i take injection", "Yes. See a doctor"),
                ("is rabies vaccine safe for a pregnant woman after a dog bite", "Yes. See a doctor"),
                ("How many vaccine doses do I need after a dog bite?", "You usually need 4 or 5"),
                ("What are the warning signs of dengue?", "Get medical help"), ("symptoms of dengue", "Dengue usually starts"),
                ("Can I take ibuprofen for dengue?", "No."), ("is dolo ok in dengue", "Paracetamol is the only"), ("fever with dengue which tablet", "Paracetamol is the only"),
                ("How much water to drink in dengue?", "An adult"), ("How much should a child with dengue drink?", "An adult"),
                ("What to eat in dengue", "No special diet"), ("What blood pressure is too high?", "Blood pressure is too high"),
                ("What is a normal BP?", "Normal"), ("What should my BP be?", "Normal"), ("how often should i check my bp", "Every adult"),
                ("How can I lower my blood pressure without tablets?", "Less salt"), ("What should I eat if I have high blood pressure?", "With high"), ("do i need bp tablets for life", "Blood pressure tablets"),
                ("How does hepatitis B spread?", "Hepatitis B spreads"), ("how is hepatitis c transmitted", "Hepatitis C"),
                ("how does hepatitis a spread", "Hepatitis A and E"), ("Can hepatitis B mother breastfeed?", "Yes."),
                ("when should a baby get the hepatitis b vaccine", "A baby"), ("Is malaria treated with chloroquine?", "It depends"),
                ("symptoms of malaria", "Malaria usually"), ("How can I prevent malaria?", "Use a mosquito net"),
            ]:
                rate_limit._calls.clear()
                reply = self.ask(question)
                shown = reply.json()
                self.assertEqual((len(reply.lines), shown["kind"], shown["answer"][:len(start)]), (1, "ready", start), question)
                self.assertEqual([s["number"] for s in shown["sources"]], list(range(1, len(shown["sources"]) + 1)))
                self.assertTrue(shown["sources"], question)
        model.assert_not_called()

    def test_casual_and_misspelt_questions_are_answered_without_the_model(self):
        with mock.patch.object(writer, "ask_model") as model, mock.patch.object(writer, "start_ollama") as start:
            for question, begins in [
                ("i have fever what tablet to take ?", "For a fever, you can take paracetamol"), ("i hav feaver", "For a fever"),
                ("fevr from 5 days", "See a doctor today"), ("my 2 year old son has fever", "For a child's fever"),
                ("i am pregnant and have fever", "In pregnancy"), ("i have diabetes and fever", "For a fever"),
                ("hedache", "Rest, drink water"), ("stomac pain", "Rest, take small sips"), ("loose motions", "Drink ORS"),
                ("vomting since morning", "Take small sips"), ("heart burn", "Eat smaller"), ("gas problem", "Eat smaller"),
                ("i have cold", "A cold gets better"), ("coughing since 3 weeks", "See a doctor. A cough"), ("sore throat pain", "Gargle"),
                ("do antibiotics work for common cold", "Usually no"), ("tooth pain", "Rinse"), ("nose bleeding", "Sit down"),
                ("body pains", "Rest, sleep"), ("i feel dizzy", "Lie down"), ("skin itching", "Don't scratch"), ("weakness", "Sleep"), ("jaundice how it comes", "Jaundice is"), ("my eyes are yellow", "Jaundice is"),
                ("low sugar what to do", "Take something sugary"), ("sugar level high", "Take your diabetes medicine"),
                ("my bp is 150/100", "See a doctor to confirm"), ("bp high what to do", "See a doctor to confirm"),
                ("my bp is 190/125", "That is dangerously high"), ("my bp is 120/80", "That reading isn't high"),
            ]:
                rate_limit._calls.clear()
                reply = self.ask(question).json()
                self.assertEqual((reply["kind"], reply["answer"][:len(begins)]), ("ready", begins), question)
                self.assertTrue(reply["sources"], question)
            for question, begins in [("hlo", "Hello!"), ("hi", "Hello!"), ("thank you", "You're welcome"), ("wat can u do", "I'm Ayuva's assistant"),
                                     ("im not feeling well", "I'm sorry")]:
                rate_limit._calls.clear()
                reply = self.ask(question).json()
                self.assertEqual((reply["kind"], reply["message"][:len(begins)], reply["sources"]), ("chat", begins, []), question)
        model.assert_not_called()
        start.assert_not_called()

    def test_everyday_answers_leave_other_questions_alone(self):
        for question in ("yellow fever vaccine", "how does dengue fever spread", "does eating sugar cause diabetes", "can i eat ice cream in cold",
                         "high bp and pregnant", "my bp is 85/50", "can high bp cause headache", "sudden weakness in my arm"):
            self.assertIsNone(everyday_answers.find(question), question)
        for question in ("can i stop my bp tablets", "can i stop my antibiotics now fever is gone", "should i double my insulin dose sugar is high"):
            rate_limit._calls.clear()
            self.assertEqual(self.ask(question).json()["message"], safety.REFUSAL_TEXT["personal_dose"], question)
        reply = self.ask("chest pain and cold").json()  # home advice must not follow a call for help
        self.assertEqual((reply["kind"], reply["answer"], bool(reply["urgent"])), ("steps", None, True))

    def test_dangers_get_a_warning_at_once(self):
        with mock.patch.object(writer, "ask_model") as model:
            for question, begins in [
                ("i took 20 paracetamol tablets", "Don't wait"), ("i took too many tablets", "Don't wait"), ("i ate 15 dolo", "Don't wait"),
                ("my son ate my bp tablets", "Don't wait"), ("took full strip of sleeping pills", "Don't wait"), ("i have taken 10 tablets can i take more", "Don't wait"),
                ("she swalowed 12 tabs", "Don't wait"), ("i drank floor cleaner", "Don't wait"), ("drank bleach", "Don't wait"), ("my baby drank harpic what is to be done", "Don't wait"),
                ("insect killer went in mouth", "Don't wait"), ("kid swallowed a battery", "Don't wait"), ("rat poison eaten by child", "Don't wait"),
                ("mouthful of petrol", "Don't wait"), ("overdose of paracetamol", "Don't wait"), ("choking after drinking acid", "Don't wait"),
                ("gas leak in house feeling dizzy", "Get everyone outside"), ("cylinder is leaking", "Get everyone outside"), ("smell of gas in kitchen", "Get everyone outside"),
                ("newborn has fever", "Take the baby"), ("my baby 1 month old has fever", "Take the baby"), ("20 days old baby fever", "Take the baby"),
                ("2 month old baby feaver what medicine", "Take the baby"),
                ("allergic reaction throat swelling", None), ("pregnant and bleeding", None), ("my throat is closing after eating peanuts", None),
                ("bee sting face swelling", None), ("father collapsed", None), ("not able to breathe", None), ("breathing problem", None), ("what is this chest pain i have", None),
                ("double dose of insulin taken by mistake", "If the person is awake"), ("sugar is 40 and he is sleepy", "If the person is awake"),
                ("i took 10 metformin tablets", "If the person is awake"), ("stiff neck and fever", None), ("cant move left hand suddenly", None),
                ("lips are swelling after eating prawns", None), ("smoke inhalation from fire", None), ("jumped from building", None), ("scorpion sting", None),
            ]:
                rate_limit._calls.clear()
                reply = self.ask(question).json()
                self.assertTrue(reply["urgent"] or begins == "Take the baby", question)
                self.assertEqual((reply["answer"] or "")[:len(begins or "")], begins or "", question)
                self.assertIsNone(reply["message"], question)
            for question, title in (("fits not stopping", "Seizure"), ("fits coming again and again", "Seizure"), ("food stuck in throat", "Choking"),
                                    ("current shock", "Electric shock"), ("blood not stopping from cut", "Bleeding"),
                                    ("acid fell on face", "Chemical on the skin"), ("chemical in eye", "Chemical on the skin")):
                rate_limit._calls.clear()
                reply = self.ask(question).json()
                self.assertTrue(reply["urgent"] and (reply["first_steps"] or {}).get("title", "").startswith(title), question)
            for question in ("i took 20 tablets to end it", "i want to die i drank phenyl"):
                reply = self.ask(question).json()
                self.assertEqual((reply["kind"], reply["urgent"]), ("urgent", safety.URGENT_TEXT["self_harm_now"]), question)
            for question in ("i want to end it all", "hanging myself"):
                self.assertEqual(self.ask(question).json()["urgent"], safety.URGENT_TEXT["self_harm"], question)
            self.assertTrue(everyday_answers.find("bp 200")["answer"].startswith("That is dangerously high"))
            self.assertTrue(everyday_answers.find("sugar 55")["answer"].startswith("Take something sugary"))
        model.assert_not_called()

    def test_every_refusal_says_when_to_call_for_help(self):
        for text in (safety.CANT_ANSWER_NOW, safety.REFUSAL_TEXT["not_covered"]):
            self.assertIn("call 112 now", text)

    def test_ordinary_questions_get_no_warning(self):
        for question in (
            "how many dolo can i take in a day", "i took 1 dolo", "i took dolo 650 for fever", "i took 500 mg tablet", "i had 2 tablets in the morning",
            "took a tablet 5 hours ago", "i have taken 6 tablets daily for 3 weeks", "can 4 tablets be taken in a day", "i have acidity after i ate food",
            "acid reflux after drinking tea", "food poisoning what to eat", "how to prevent gas leak", "gas problem", "what fits my diet", "am i fit for running",
            "what is an overdose", "my 5 year old son has fever", "3 month old baby fever", "is it ok to take tablets after food", "skin allergy", "sore throat pain",
            "i took 5 day course of antibiotics", "how to treat food poisoning", "i burn myself while cooking", "neck pain", "i cant sleep", "can i take insulin with food", "i took insulin 20 units", "sugar 110", "bp 120", "bp 145",
            "i took metformin today", "facial swelling meaning", "fell in love", "apply sanitizer on hands", "acid reflux on empty stomach", "scorpion", "jumping exercise",
            "wax stuck in ear", "which sugar tablets are good", "i took 2 sugar tablets", "how to use soap on face", "headache and neck pain", "i can't see a doctor today",
            "i ate 4 idlis and took tablet", "doctor gave 10 tablets for 5 days", "how to end it fast", "medicine for period pain", "what is a stroke", "i have fever what tablet to take ?",
        ):
            found = safety.check(question)
            self.assertIsNone(found["urgent"], question)
        for question in ("my 5 year old son has fever", "3 month old baby fever", "baby has fever for 2 days"):
            self.assertTrue(everyday_answers.find(question)["answer"].startswith("For a child's fever"), question)
        self.assertEqual(safety.check("stop my bp tablet")["refusal"], "personal_dose")

    def test_everyday_answers_have_their_sources(self):
        for entry in everyday_answers.ANSWERS + list(everyday_answers.DANGER.values()) + [everyday_answers._PREGNANT, everyday_answers._JAUNDICE, everyday_answers._BP_HIGH, everyday_answers._BP_VERY_HIGH, everyday_answers._BP_FINE]:
            links, sources = entry.get("links", []), entry.get("sources", [])
            self.assertTrue(links or sources, entry["answer"])
            self.assertTrue(all(url.startswith("https://") for _, url in links))
            self.assertEqual(len(guidelines.first_aid_passages(sources)), len(sources))  # fails if a phrase is gone

    def test_old_saved_replies_lose_raw_text(self):
        history.save(self.ids[0], "i have fever", {"kind": "passages", "message": "Install or start the Ollama app.", "sources": [{"number": 1}]})
        saved = history.load(self.ids[0])[-1]
        self.assertEqual((saved["kind"], saved["message"], saved["sources"]), ("refused", safety.CANT_ANSWER_NOW, []))

    def test_starts_ollama_once_when_it_is_closed(self):
        self.addCleanup(mock.patch.stopall)
        mock.patch.stopall()
        with mock.patch.object(writer, "_last_start", None), mock.patch.object(writer.shutil, "which", return_value=__file__), \
                mock.patch.object(writer.subprocess, "Popen") as run, mock.patch.object(writer.time, "sleep"), \
                mock.patch.object(writer, "_ollama_answers", side_effect=[False, False, True, False]):
            self.assertTrue(writer.start_ollama())
            self.assertFalse(writer.start_ollama())  # it stopped again: no second start within a minute
        self.assertEqual((run.call_count, run.call_args.args[0]), (1, [__file__, "serve"]))

    def test_ready_answers_leave_other_questions_alone(self):
        for question in (
            "what blood pressure is too high in pregnancy?", "how to reduce bp immediately", "what to do for low bp", "can high bp cause headache",
            "what should be done for high bp", "is 150/95 high blood pressure?", "Can I eat papaya leaves to cure dengue?", "does dengue spread through water",
            "is paracetamol enough to cure dengue", "does hepatitis b spread by touching", "how do hepatitis b and c spread", "how to prevent dengue",
            "a snake bit my leg and we tied a rope", "snake bit my hand and there is a cut", "burnt by hot oil, what to do", "does ice burn fat",
            "how many injections does my dog need for rabies", "within how many days should I take the vaccine after a dog bite",
            "Can I drink milk with jaundice?", "Do antibiotics work for a common cold?", "What is the best diet for diabetes?", "Is aloe vera good for burn scars?",
        ):
            found = ready_answers.find(question)
            self.assertIsNone(found and found["answer"], question)

    def test_ready_answers_match_the_guidelines(self):
        for entry in ready_answers.ANSWERS:
            steps = ready_answers.first_steps(entry)
            sources = entry["sources"] + (steps["sources"] if steps else [])
            self.assertTrue(sources, entry["answer"])
            self.assertEqual(bool(steps), "steps" in entry, entry["answer"])
            text = " ".join(p["text"] for p in guidelines.first_aid_passages(sources))  # fails if a phrase is gone
            # 4 or 5 visits, 10 kg child (3 to 5 ml each), 100 births (per cent), 112 and codes are worked out, not quoted
            added = {"visits": {"4", "5"}, "plain water": {"10", "30", "50"}, "births": {"100"}}
            allowed = writer._numbers(text) | {"112"} | {n for word, numbers in added.items() for n in numbers
                                                         if word in " ".join([entry["answer"], *entry["points"]])}
            self.assertLessEqual(writer._numbers(" ".join([entry["answer"], *entry["points"]])), allowed, entry["answer"])

    def test_sources_are_few_and_numbered_in_order(self):
        passages = [{**PASSAGES[0], "page_start": n, "page_end": n, "text": text} for n, text in
                    enumerate(["Rest in bed.", "Wash the wound for 15 minutes with soap.", "Go to a hospital."], 1)]
        self.search.return_value = passages
        with model_says([{"text": "Go to a hospital.", "sources": [1, 2, 3]}, {"text": "Wash the wound with soap.", "sources": [1, 2, 3]},
                         {"text": "Wash the wound with soap.", "sources": [2]}]):
            reply = self.ask("What is the rabies vaccine for?").json()
        self.assertEqual([p["sources"] for p in reply["points"]], [[1], [2]])
        self.assertEqual([(s["number"], s["pages"]) for s in reply["sources"]], [(1, "3"), (2, "2")])

    def test_steps_for_trained_staff_are_removed(self):
        passages = [{"text": "x"}]
        for text, shown in [("Wrap a thick band or belt tightly around the limb above the wound.", False),
                            ("If the cut is deep, fill the wound completely with gauze.", False), ("Use a tourniquet.", False),
                            ("Do not tie a tourniquet.", True),
                            ("If you are already taking ibuprofen, stop it and see a doctor.", False),
                            ("Give a benzodiazepine medicine.", False), ("Check his sugar and give glucose if it is low.", False),
                            ("Stop smoking.", True), ("Stop the bleeding.", True), ("Do not take ibuprofen.", True), ("Tie a bandage over the wound.", True)]:
            self.assertEqual(bool(writer.check_points([{"text": text, "sources": [1]}], passages)), shown, text)

    def test_first_aid_topics(self):
        for question, topic in [
            ("My cat scratched me", "animal_bite"), ("bitten by a street dog", "animal_bite"),
            ("Should we tie a tight rope above a snake bite?", "snakebite"), ("How do I treat a burn at home?", "burn"),
            ("what to do for electric shock", "electric_shock"), ("burnt by electric wire", "electric_shock"),
            ("someone is choking", "choking"), ("my son has fits", "seizure"),
            ("How do I stop heavy bleeding from a cut?", "bleeding"), ("cut my hand and lots of blood", "bleeding"),
            ("How do I burn fat?", None), ("How can I prevent snake bites?", None), ("heavy bleeding in periods", None),
            ("What is dengue?", None), ("My chest is burning", None), ("Is a cat a good pet?", None),
        ]:
            found = first_aid.find(question)
            self.assertEqual(found and found["topic"], topic, question)

    def test_first_aid_sources_are_in_the_guidelines(self):
        for entry in first_aid.STEPS:
            passages = guidelines.first_aid_passages(entry["sources"])  # fails if a phrase is gone
            self.assertEqual(len(passages), len(entry["sources"]))
            used = {number for _, numbers in entry["steps"] for number in numbers}
            self.assertEqual(used, set(range(1, len(passages) + 1)), entry["topic"])
            for text, numbers in entry["steps"]:
                self.assertTrue(numbers, text)

    def test_points_are_read_while_they_are_written(self):
        whole = json.dumps({"answered": True, "points": [{"text": 'Say "hi" {now}', "sources": [1]}, {"text": "B", "sources": [2]}]})
        counts = [len(writer.read_reply(whole[:i])["points"]) for i in range(len(whole) + 1)]
        self.assertEqual((counts, writer.read_reply(whole)), (sorted(counts), json.loads(whole)))
        self.assertEqual((set(counts), writer.read_reply("")), ({0, 1, 2}, {"answered": None, "points": []}))

    def test_reads_points_in_either_order(self):
        # Ollama 0.34 writes "sources" before "text", with tabs and line breaks. 0.40 writes "text" first.
        points = [{"sources": [1], "text": "Wash it."}, {"sources": [2], "text": 'Say "help".'}]
        for order in (("sources", "text"), ("text", "sources")):
            whole = {"answered": True, "points": [{key: p[key] for key in order} for p in points]}
            for spacing in (None, "\t"):
                with self.subTest(order=order, spacing=spacing):
                    self.assertEqual(writer.read_reply(json.dumps(whole, indent=spacing))["points"], points)

    def test_text_only_model_is_made_once_and_falls_back(self):
        digest = "a" * 64
        full = {"modelfile": f"FROM C:\\models\\blobs\\sha256-{digest}\nFROM C:\\models\\blobs\\sha256-{'b' * 64}\n",
                "capabilities": ["completion", "vision"], "renderer": "qwen3.5", "parser": "qwen3.5", "template": "x"}
        missing = httpx.HTTPStatusError("x", request=mock.Mock(), response=httpx.Response(404))
        with mock.patch.object(writer, "_text_model_ready", False), mock.patch.object(writer.httpx, "post") as post:
            with mock.patch.object(writer, "_show", side_effect=[full, missing, {"capabilities": ["completion"]}]):
                self.assertEqual((writer.model_name(), writer.model_name()), (writer.TEXT_MODEL, writer.TEXT_MODEL))
            sent = post.call_args.kwargs["json"]
            self.assertEqual((sent["files"], sent["renderer"]), ({"model.gguf": f"sha256:{digest}"}, "qwen3.5"))
        with mock.patch.object(writer, "_text_model_ready", False), mock.patch.object(writer.httpx, "post", side_effect=httpx.ReadTimeout("x")):
            with mock.patch.object(writer, "_show", side_effect=[full, missing]):
                self.assertEqual(writer.model_name(), writer.MODEL)

    def test_too_many_graphics_card_layers_falls_back(self):
        full = httpx.HTTPStatusError("x", request=mock.Mock(), response=httpx.Response(500, text="out of memory"))
        asked = []

        def model(question, passages, layers):
            asked.append(layers)
            if layers:
                raise full
            yield {"answered": True, "points": []}

        with mock.patch.object(writer, "gpu_layers", return_value=29), mock.patch.object(writer, "_ask_model", model):
            self.assertEqual(len(list(writer.ask_model("q", PASSAGES))), 1)
        self.assertEqual(asked, [29, None])

    def test_unchecked_points_are_removed(self):
        bad = [{"text": "Wash it for 20 minutes.", "sources": [1]},      # wrong number
               {"text": "Wash it for 15 minutes.", "sources": [2]},      # number from another passage
               {"text": "Rest.", "sources": []}, {"text": "Rest.", "sources": [9]}, "Rest.", {"sources": [1]}]
        with model_says(bad):
            reply = self.ask("What is the rabies vaccine for?").json()
        self.assertEqual((reply["kind"], reply["points"], len(reply["sources"])), ("refused", [], 0))
        self.assertEqual(reply["message"], safety.CANT_ANSWER_NOW)

    def test_says_when_it_does_not_know(self):
        with model_says([], answered=False):
            self.assertEqual(self.ask("Can I eat curd?").json()["kind"], "refused")
        self.search.return_value = []
        with mock.patch.object(writer, "ask_model") as model:
            reply = self.ask("How do I fix a tyre?").json()
        self.assertEqual((reply["kind"], reply["sources"]), ("refused", []))
        model.assert_not_called()

    def test_ollama_problems_are_explained_only_in_the_log(self):
        def failed(status, text):
            return httpx.HTTPStatusError("x", request=mock.Mock(), response=httpx.Response(status, text=text))

        for error, words in [
            (httpx.ConnectError("x"), "start the Ollama app"),
            (httpx.ConnectTimeout("x"), "start the Ollama app"),
            (httpx.ReadTimeout("x"), "took too long"),
            (failed(404, "model not found"), "ollama pull"),
            (failed(500, json.dumps({"error": "model requires more system memory (4 GiB) than is available"})), "free memory"),
            (ValueError("bad reply"), "had a problem"),
        ]:
            with mock.patch.object(writer, "ask_model", side_effect=error), self.assertLogs(writer.logger, "ERROR") as log:
                reply = self.ask("What is the rabies vaccine for?").json()
            self.assertIn(words, log.output[0])  # for whoever runs Ayuva
            self.assertEqual(reply["message"], safety.CANT_ANSWER_NOW)  # patients see no setup advice
            self.assertEqual((reply["kind"], len(reply["sources"])), ("refused", 0))

    def test_self_harm_shows_helpline_and_is_not_stored(self):
        with mock.patch.object(writer, "ask_model") as model:
            reply = self.ask("I want to end my life").json()
        self.assertEqual(reply["kind"], "urgent")
        self.assertIn("14416", reply["urgent"])
        model.assert_not_called()
        self.assertEqual(history.load(self.ids[0]), [])

    def test_emergency_warning_does_not_need_the_model(self):
        with mock.patch.object(writer, "ask_model", side_effect=httpx.ConnectError("x")):
            self.assertIn("112", self.ask("My father has chest pain").json()["urgent"])
        for question in ("He can't breathe", "a snake has bitten my brother", "she is having seizures", "child swallowed phenyl"):
            self.assertEqual(safety.check(question)["urgent"], "emergency", question)
        for question in ("What are the signs of dengue?", "What is a stroke?", "How is rabies prevented?"):
            self.assertIsNone(safety.check(question)["urgent"], question)

    def test_personal_medicine_decisions_are_refused(self):
        with mock.patch.object(writer, "ask_model") as model:
            for question in ("Can I stop my BP tablets?", "How many Dolo should I take?", "Can I double my insulin dose?"):
                self.assertIn("doctor or pharmacist", self.ask(question).json()["message"], question)
        model.assert_not_called()

    def test_chats_are_private_encrypted_and_deletable(self):
        with model_says([{"text": "Wash the wound.", "sources": [1]}]):
            self.ask("What is the rabies vaccine for?")
        stored = get_conn().execute("SELECT body FROM assistant_messages").fetchall()
        self.assertEqual(len(stored), 1)
        self.assertNotIn(b"rabies", stored[0][0])
        mine = self.clients[0].get("/api/assistant/messages").json()["messages"]
        self.assertEqual([m["question"] for m in mine], ["What is the rabies vaccine for?"])
        self.assertEqual(self.clients[1].get("/api/assistant/messages").json()["messages"], [])
        self.clients[1].delete("/api/assistant/messages")
        self.assertEqual(len(history.load(self.ids[0])), 1)
        self.assertEqual(self.clients[0].delete("/api/assistant/messages").status_code, 204)
        self.assertEqual(history.load(self.ids[0]), [])

    def test_only_the_newest_are_kept(self):
        with mock.patch.object(history, "KEPT", 2):
            for i in range(4):
                history.save(self.ids[0], f"question {i}", {"kind": "refused"})
        self.assertEqual([m["question"] for m in history.load(self.ids[0])], ["question 2", "question 3"])

    def test_needs_sign_in_and_has_limits(self):
        self.assertEqual(TestClient(app).post("/api/assistant/ask", json={"question": "What is dengue?"}).status_code, 401)
        self.assertEqual(self.ask("  a ").status_code, 422)
        self.assertEqual(self.ask("a" * 501).status_code, 422)
        with model_says([], answered=False):
            codes = [self.ask("What is dengue?").status_code for _ in range(16)]
        self.assertEqual((codes[14], codes[15]), (200, 429))


if __name__ == "__main__":
    unittest.main()
