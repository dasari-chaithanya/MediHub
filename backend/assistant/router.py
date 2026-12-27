import json
import logging
import threading
from typing import Annotated, Any, Dict, Iterator

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from assistant import guidelines, history
from assistant.answer import answer_in_pieces, load_model
from auth.dependencies import get_current_user
from auth.rate_limit import limit

logger = logging.getLogger("ayuva")
router = APIRouter(prefix="/api/assistant", tags=["Assistant"])

User = Annotated[Dict[str, Any], Depends(get_current_user)]


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(..., min_length=2, max_length=500)


@router.get("/messages")
def messages(user: User):
    # The page asks for this when it opens, so the model can load while the person types
    threading.Thread(target=load_model, daemon=True).start()
    return {"messages": history.load(user["user_id"]), "topics": guidelines.TOPICS}


@router.delete("/messages", status_code=204)
def clear_messages(user: User):
    history.clear(user["user_id"])


@router.post("/ask")
def ask(body: Question, user: User):
    """
    Answer a health question from the guidelines, or say that they don't cover it.

    The reply is one JSON object per line: {"reply": ...} each time there is more to show (the last
    one is finished), or {"error": "..."} if something breaks.
    """
    limit(f"assistant:{user['user_id']}", times=15, seconds=60)
    return StreamingResponse(_lines(body.question, user["user_id"]), media_type="application/x-ndjson")


def _lines(question: str, user_id: str) -> Iterator[str]:
    try:
        reply: Dict[str, Any] = {}
        for reply in answer_in_pieces(question):
            if reply["kind"] == "writing":
                yield json.dumps({"reply": {"message_id": None, "asked_at": None, "question": question, **reply}}) + "\n"
        if reply["kind"] == "urgent":  # self-harm: shown once, never stored
            reply = {"message_id": None, "asked_at": None, "question": question, **reply}
        else:
            reply = history.save(user_id, question, reply)
        yield json.dumps({"reply": reply}) + "\n"
    except Exception as error:
        logger.error("Assistant failed: %s", type(error).__name__, exc_info=True)
        yield json.dumps({"error": "The assistant isn't available right now. If it's urgent, call 112 or see a doctor."}) + "\n"
