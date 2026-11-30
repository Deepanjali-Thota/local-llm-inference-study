import json
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import Ticket, build_prompt

URL = "http://127.0.0.1:11434/api/generate"
MODEL = "llama3.2:3b"
LEVELS = [1, 2, 4, 8]
PER_LEVEL = 16

texts = []
for name in ["data/tickets.json", "data/tickets_heldout2.json"]:
    with open(name, encoding="utf-8") as f:
        texts += [t["text"] for t in json.load(f)]


def classify(text):
    start = time.perf_counter()
    requests.post(URL, json={
        "model": MODEL,
        "prompt": build_prompt(text),
        "stream": False,
        "format": Ticket.model_json_schema(),
        "options": {"temperature": 0},
    }, timeout=600).raise_for_status()
    return time.perf_counter() - start


classify("Warm-up ticket: hello")

print("| Concurrency | Wall time (s) | Tickets/min | Median latency (s) | Max latency (s) |")
print("|---|---|---|---|---|")
for i, c in enumerate(LEVELS):
    batch = texts[i * PER_LEVEL:(i + 1) * PER_LEVEL]
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=c) as pool:
        latencies = list(pool.map(classify, batch))
    wall = time.perf_counter() - start
    print(f"| {c} | {wall:.1f} | {len(batch) / wall * 60:.1f} | "
          f"{statistics.median(latencies):.2f} | {max(latencies):.2f} |")