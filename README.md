# Ayuva

Medicine search and tablet scanner, a medicine safety check, first-aid guides, an emergency card, medicine reminders, an encrypted health file locker, nearby
hospitals and pharmacies, and an assistant that answers from Indian health ministry, WHO and NHS advice. It is the new version of MediHub.

**Ayuva is a student project, not medical advice.** No doctor or pharmacist has reviewed its health information, and the
doses and side effects of the medicines have not been checked against a source. In an emergency in India, call 112.

| Home | Assistant |
| --- | --- |
| ![Home page](docs/screenshots/home.png) | ![Assistant answering a question about a burn](docs/screenshots/assistant.png) |
| **Medicine Safety** | **Emergency** |
| ![Medicine Safety page](docs/screenshots/medicine-safety.png) | ![Emergency page](docs/screenshots/emergency.png) |

## What is in here

- `backend`: FastAPI and SQLite, Python 3.10. `starter.db` holds the 1,065 medicines and no personal data. The first start
  copies it to `ayuva.db`, where accounts and health data are kept. Tests are in `tests`, and scripts you run by hand are in `tools`
- `frontend`: Next.js
- `docs`: screenshots

The older MediHub (plain JavaScript and Node.js) is in this repository's history, at
[commit f285aee](https://github.com/dasari-chaithanya/medihub/tree/f285aee).

## First time

You need Python 3.10, Node.js, [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) to scan medicine strips and,
for the assistant's AI answers, [Ollama](https://ollama.com/download).

In PowerShell, from this folder:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
ollama pull qwen3.5:4b

cd ..\frontend
npm install
```

Ayuva has its own `.venv` because other projects on the same Python can have versions that clash.

## Every time

Terminal 1:

```powershell
cd backend
.\.venv\Scripts\python -m uvicorn main:app --reload --port 8000
```

Terminal 2:

```powershell
cd frontend
npm run dev
```

Then open http://localhost:3000.

## Assistant

It runs on this computer. It needs no API key, and questions are not sent to any company. The first
question downloads a 70 MB search model.

- For common emergencies (bites, burns, choking, bleeding, fits, electric shock) it shows fixed
  first-aid steps from the guidelines at once. These don't use the AI.
- Common questions, such as fever or a cold, have fixed answers, also without the AI.
- For other questions the AI writes the answer, and each line appears once it has been checked against its page.
- If Ollama isn't running, the fixed steps and answers still work. Other questions get a message that says what is missing.

The first time, Ayuva makes a text-only copy of the model in Ollama (`ayuva-qwen3.5-4b`). It shares
its files with `qwen3.5:4b`, so keep both. It leaves out the image reader, which frees about 1 GB of
graphics memory. Answers are fastest with the laptop plugged in and other heavy apps closed.

On a laptop with a small graphics card, find the fastest setting once (about 5 minutes, in `backend`):
`.\.venv\Scripts\python tools\tune_assistant.py`. It saves the result in `assistant_gpu_layers.txt`.
Delete that file to go back to Ollama's own choice.

To check the answers and their speed: `.\.venv\Scripts\python tools\check_assistant.py` in `backend`.
To see what slows them down (about 3 minutes): `.\.venv\Scripts\python tools\check_speed.py`.

## Nearby care

`backend\care\data` holds about 246,000 hospitals, clinics, pharmacies, labs and blood banks in India,
and 335,000 areas to search by name. The first start packs them into `care.db` (about 73 MB), which
takes some seconds. It is separate from `ayuva.db` and can be deleted; it is made again. Searches run on
this computer, and Ayuva doesn't save or send the location.

- Places come from [Overture Maps](https://overturemaps.org) (data from Meta, Microsoft and Foursquare;
  CDLA Permissive 2.0 and Apache 2.0). Areas are © OpenStreetMap contributors (ODbL), through Overture Maps.
- Nobody has checked each place. Some are missing, closed or in the wrong spot, and "government" is judged
  from the name. The list doesn't know opening hours or emergency wards.
- To update it, see the top of `care\build_data.py`.

## Medicine safety

The Medicine Safety page works from fixed lists and rules, without AI or internet:

- **Clashes and shared ingredients**: 295,184 pairs of drugs from [DDInter 2.0](https://ddinter2.scbdd.com)
  (CC BY-NC-SA 4.0, not for commercial use), through the
  [OpenMRS DDI knowledge base](https://github.com/pbiondich/openmrs-ddi-knowledge-base) (MPL 2.0).
  It lacks some medicines common in India, such as domperidone and aceclofenac. The page says when it does.
- **One name, different medicines**: 884 brand names from the
  [Indian Medicine Dataset](https://github.com/junioralive/Indian-Medicine-Dataset) (MIT), not compared with real packs.
- **Can I take it now?**: paracetamol and ibuprofen tablets for adults, from Indian labels named at the top of
  `backend\medicine_safety\doses.py`. **A doctor or pharmacist should review that file before real patients use the page.**

The first start packs the lists into `medicine_safety\data\safety.db` (about 27 MB), which can be deleted and is made
again. Doses people write down are in `ayuva.db`. To update the lists, see the top of `medicine_safety\build_data.py`.

## Emergency page and health profile

- **First-aid guides**: 13 fixed guides, not AI. Seven are the assistant's own steps, and six are reworded from the pages named
  in `backend\emergency\guides.py`. **A doctor should review that file before real patients use the page.**
- **Health profile**: stored encrypted in `ayuva.db`. Medicine Safety uses its allergies, age, weight and conditions.
  Medicine families for allergies, such as penicillins, are in `backend\medicine_safety\allergies.py`, also not reviewed yet.
- **Emergency card**: its QR code holds the details as plain text and no link, so any phone can read it without internet.
  Anyone who scans it can read it.

## Keep safe

`backend\.file_key` opens the encrypted health files, health profiles and assistant chats. Back it up somewhere else.
Without it they can't be opened. Never put it, `.env` or `ayuva.db` on GitHub.

## Tests

```powershell
cd backend
.\.venv\Scripts\python -m unittest discover -s tests
```

Three more are run one at a time: `test_auth.py`, `test_medicine_recognition.py` and `test_medidex_api.py`.

```powershell
$env:PYTHONPATH = "."
.\.venv\Scripts\python tests\test_auth.py
```

`tools\run_regression_tests.py` needs photos of medicine strips, which aren't in this repository.

## Sources and licences

The data keeps the licences of the people who made it. DDInter and the WHO texts are **not for commercial use**.

| What | From | Licence |
| --- | --- | --- |
| Medicine clashes | DDInter 2.0, through the OpenMRS DDI knowledge base | CC BY-NC-SA 4.0; MPL 2.0 |
| Brand names | Indian Medicine Dataset | MIT |
| Hospitals and other places | Overture Maps | CDLA Permissive 2.0 and Apache 2.0 |
| Areas | © OpenStreetMap contributors, through Overture Maps | ODbL |
| Guideline texts | World Health Organization, one of them with the ICRC | CC BY-NC-SA 3.0 IGO |
| Guideline texts | Ministry of Health and Family Welfare, Government of India | Owned by the ministry; exact terms not confirmed |
| Everyday answers and some first-aid steps | Reworded from the pages linked in the app | Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) |

The title and pages of each guideline are in `backend/assistant/data/guideline_passages.json`. The texts were cut into short
passages. This adaptation was not created by WHO, and WHO is not responsible for its content or accuracy.
