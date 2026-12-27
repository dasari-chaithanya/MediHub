"""
Finds the fastest way to split the assistant's model between the graphics card and the processor on
this computer, and saves it in assistant_gpu_layers.txt. Takes about 5 minutes. Needs Ollama.
Run it with other heavy apps closed and the laptop plugged in.
    python tools\tune_assistant.py
"""
import os
import sys
from typing import Optional, Tuple

import httpx

import use_backend  # noqa: F401  (must come first)

from assistant.answer import CONTEXT, GPU_LAYERS_FILE, OLLAMA_URL, model_name, setup_problem

LAYERS = [None, 24, 27, 29, 31, 33]  # None: Ollama's own choice. 33 is the whole model.
WRITTEN = 60  # tokens
ANSWER = 180  # tokens in a usual answer


def speed(layers: Optional[int]) -> Tuple[float, float]:
    """Tokens a second for reading and for writing."""
    options = {"num_ctx": CONTEXT, "num_predict": WRITTEN, "temperature": 0}
    if layers is not None:
        options["num_gpu"] = layers
    # About as long as a real question with its guideline passages
    text = " ".join(f"Line {i}: wash hands and drink clean water." for i in range(110))
    response = httpx.post(
        f"{OLLAMA_URL}/api/chat",
        json={"model": model_name(), "stream": False, "think": False, "options": options,
              "messages": [{"role": "user", "content": f"{text}\nWrite a long story about these lines."}]},
        timeout=httpx.Timeout(240, connect=1),
    )
    response.raise_for_status()
    reply = response.json()
    return (reply["prompt_eval_count"] / (reply["prompt_eval_duration"] / 1e9),
            reply["eval_count"] / (reply["eval_duration"] / 1e9))


def unload() -> None:
    httpx.post(f"{OLLAMA_URL}/api/generate", json={"model": model_name(), "keep_alive": 0}, timeout=60)


def main() -> None:
    problem = setup_problem()
    if problem:
        sys.exit(problem)
    results = []
    for layers in LAYERS:
        name = "Ollama's choice" if layers is None else f"{layers} layers"
        unload()  # each try starts with an empty card
        try:
            reading, writing = speed(layers)
        except httpx.HTTPError as error:
            print(f"{name}: didn't work ({type(error).__name__})")
            continue
        seconds = 1400 / reading + ANSWER / writing
        print(f"{name}: reads {reading:.0f} and writes {writing:.1f} tokens a second, about {seconds:.0f} s for an answer")
        results.append((seconds, layers, name))
    unload()
    if not results:
        sys.exit("Nothing worked. Is another app using the graphics card?")
    _, layers, name = min(results, key=lambda r: r[0])
    if layers is None:
        if os.path.exists(GPU_LAYERS_FILE):
            os.remove(GPU_LAYERS_FILE)
    else:
        with open(GPU_LAYERS_FILE, "w", encoding="utf-8") as f:
            f.write(str(layers))
    print(f"Fastest: {name}. Ayuva will use it from now on.")


if __name__ == "__main__":
    main()
