"""
Finds what holds the assistant back on this laptop: heat, a power limit, full memory or another app.
Only measures, and changes nothing. Takes about 3 minutes. Needs Ollama. Windows with an NVIDIA card.
    python tools\check_speed.py
The result is saved in speed_check.txt on this computer.
"""
import os
import subprocess
import sys
import threading

import httpx

import use_backend  # noqa: F401  (must come first)

from assistant.answer import OLLAMA_URL, model_name, setup_problem

SAVED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "speed_check.txt")
CARD = "pstate,temperature.gpu,power.draw,enforced.power.limit,clocks.gr,clocks.max.gr,clocks.mem,utilization.gpu,memory.used"
# The bits NVIDIA uses to say why the card isn't at full speed
REASONS = {0x1: "idle", 0x4: "power limit", 0x8: "hardware slowdown", 0x20: "heat (software)", 0x40: "heat (hardware)",
           0x80: "power brake"}
POWERSHELL = """
$c = Get-CimInstance Win32_PerfFormattedData_Counters_ProcessorInformation -Filter "Name='_Total'"
$m = Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
"processor: $($c.PercentProcessorTime)% busy, at $($c.PercentProcessorPerformance)% of its normal speed; memory: $($m.AvailableMBytes) MB free, $($m.PagesInputPersec) pages a second read back from disk"
"""
COMPUTER = """
$b = Get-CimInstance Win32_Battery
if ($b) { "battery: $($b.EstimatedChargeRemaining)%, status $($b.BatteryStatus) (1 means running on battery)" }
powercfg /getactivescheme
$p = Get-ItemProperty 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Power\\User\\PowerSchemes'
"power mode when plugged in: $($p.ActiveOverlayAcPowerScheme)"
"apps using the most memory:"
Get-Process | Group-Object ProcessName | ForEach-Object { [pscustomobject]@{ n = $_.Name; mb = [int](($_.Group | Measure-Object WorkingSet64 -Sum).Sum / 1MB) } } |
  Sort-Object mb -Descending | Select-Object -First 8 | ForEach-Object { "  $($_.n): $($_.mb) MB" }
"""


def run(*command: str) -> str:
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=30)
        return (done.stdout or done.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"not available ({type(error).__name__})"


def powershell(script: str) -> str:
    return run("powershell", "-NoProfile", "-Command", script)


def card() -> str:
    text = run("nvidia-smi", f"--query-gpu={CARD}", "--format=csv,noheader")
    for field in ("clocks_event_reasons.active", "clocks_throttle_reasons.active"):  # renamed by NVIDIA
        try:
            active = int(run("nvidia-smi", f"--query-gpu={field}", "--format=csv,noheader"), 16)
        except ValueError:
            continue
        return f"{text}; held back by: {', '.join(name for bit, name in REASONS.items() if active & bit) or 'nothing'}"
    return text


def write_something(layers: int, result: dict) -> None:
    try:
        response = httpx.post(
            f"{OLLAMA_URL}/api/chat",
            json={"model": model_name(), "stream": False, "think": False,
                  "options": {"num_ctx": 1024, "num_predict": 120, "temperature": 0, "num_gpu": layers},
                  "messages": [{"role": "user", "content": "Write a long story about a river."}]},
            timeout=httpx.Timeout(240, connect=1),
        )
        response.raise_for_status()
        reply = response.json()
        result["speed"] = f"{reply['eval_count'] / (reply['eval_duration'] / 1e9):.1f} tokens a second"
    except httpx.HTTPError as error:
        result["speed"] = f"didn't work ({type(error).__name__})"


def main() -> None:
    problem = setup_problem()
    if problem:
        sys.exit(problem)
    with open(SAVED, "w", encoding="utf-8") as f:
        def say(text: str) -> None:
            print(text)
            f.write(f"{text}\n")
            f.flush()

        say(powershell(COMPUTER))
        say(f"card columns: {CARD}")
        for name, layers in (("Only the processor", 0), ("Everything on the graphics card", 33)):
            httpx.post(f"{OLLAMA_URL}/api/generate", json={"model": model_name(), "keep_alive": 0}, timeout=60)
            say(f"\n{name}\n  before: {card()}")
            result: dict = {}
            writing = threading.Thread(target=write_something, args=(layers, result))
            writing.start()
            while writing.is_alive():
                say(f"  {card()}\n    {powershell(POWERSHELL)}")
                writing.join(timeout=3)
            say(f"  -> {result['speed']}")
        httpx.post(f"{OLLAMA_URL}/api/generate", json={"model": model_name(), "keep_alive": 0}, timeout=60)
    print(f"Saved in {SAVED}")


if __name__ == "__main__":
    main()
